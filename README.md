# From a pull request to AWS Lambda

Build a Python greeting function, catch a regression in a pull request, and release the tested ZIP to a private Lambda function. The first two lessons work without an AWS account. The deployment uses GitHub Actions, AWS CloudFormation and short-lived OIDC credentials.

```text
Pull request ──► unit tests ──► run handler from ZIP ──► save artifact
Push to main ──► same checks ──► download artifact ──► deploy ──► invoke and check SHA
```

## 1. Run the application

Open a terminal in this directory. Use Python 3.13 and a Bash or Zsh shell. No Python packages are required.

```sh
python3 app.py Ada
python3 -m unittest discover -s tests -v
python3 scripts/build.py
```

Expect `{"message": "Hello, Ada!", "revision": "local"}`, six passing tests and a verified `dist/function.zip`. The build packages app.py as index.py to match Lambda's index.handler entry point. It adds release.py containing the commit SHA in Actions. The isolated Python process loads the handler from the archive, catching missing files before deployment.

## 2. Try continuous integration

Create an empty GitHub repository with Actions enabled. Replace OWNER and REPO below. Run these commands from the project directory.

```sh
git init -b main
git add .
git commit -m "Add tested Lambda pipeline"
git remote add origin https://github.com/OWNER/REPO.git
git push -u origin main
```

Open **Actions → Test and release → test**. Inspect the tests, download the lambda artifact and expand **Show repository identity options**. Save the subject strings for the next lesson. The deploy job stays skipped until AWS_ROLE_ARN is set.

**Experiment** — Create a branch with `git switch -c test-regression`. In app.py replace `name.strip()` in the greeting with `name`. Commit, push the branch and open a pull request. Look for the whitespace failure in test_spaces_and_unicode. Restore the original line and push again. Require the test check in your main branch rules before allowing merges. Review changes to workflows and application code because main can deploy once configured.

## 3. Bootstrap a sandbox AWS account

Use AWS CLI v2 with an authenticated sandbox profile authorized to manage CloudFormation, IAM roles, Lambda and CloudWatch Logs. AWS usage can incur charges. This example uses us-west-2, a three-day log retention period and no public URL. Check the account before creating resources.

```sh
export AWS_REGION=us-west-2
aws sts get-caller-identity
```

In **IAM → Identity providers**, look for `token.actions.githubusercontent.com`. Reuse it if it has the audience `sts.amazonaws.com`. If absent, choose **Add provider → OpenID Connect**, enter `https://token.actions.githubusercontent.com` and audience `sts.amazonaws.com`. This account-wide provider is separate from the tutorial stack.

Copy the exact main branch subject from the test job. GitHub documents the [subject formats and rollout](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws). For new repositories created after July 15, 2026 or repositories opted into immutable claims, use the immutable version containing IDs. Older repositories typically use the legacy version. This example assumes standard GitHub.com branch claims without a custom subject or GitHub environment.

Replace the quoted placeholder with that value, keeping the quotes.

```sh
SUBJECT='PASTE_FULL_SUBJECT_HERE'
aws cloudformation validate-template --template-body file://infra/stack.yml
aws cloudformation deploy --stack-name cicd-greeting \
  --template-file infra/stack.yml --capabilities CAPABILITY_IAM \
  --parameter-overrides GitHubSubject="$SUBJECT"
aws cloudformation describe-stacks --stack-name cicd-greeting \
  --query 'Stacks[0].Outputs[?OutputKey==`RoleArn`].OutputValue' --output text
```

CloudFormation creates a placeholder function, a log group and two roles. Lambda can write its logs. GitHub can update code, check status and invoke only this function. CloudFormation owns the initial code and configuration. Actions owns later code releases. After replacing the function or changing its inline bootstrap code, run the pipeline again.

## 4. Enable continuous deployment

Under **GitHub repository → Settings → Secrets and variables → Actions → Variables**, add a repository variable named `AWS_ROLE_ARN` with the printed role ARN. No AWS access keys go in GitHub.

Choose **Actions → Test and release → Run workflow → main**. Future pushes to main trigger the same pipeline. The deploy job requests a temporary AWS session, uploads the exact tested ZIP, waits for Lambda, then invokes it. A function error can accompany a successful HTTP response, so scripts/verify.py checks the invocation metadata, greeting and commit SHA.

Verify independently with your AWS CLI profile in the same region.

```sh
mkdir -p dist
aws lambda invoke --function-name cicd-greeting \
  --cli-binary-format raw-in-base64-out --payload '{"name":"Ada"}' dist/ada.json
cat dist/ada.json
```

Compare revision with the commit shown in Actions. To practice a release, change the default name in app.py and its expected value in tests/test_app.py, then merge through a pull request. Invoke with `--payload '{}'` to see the new default.

## 5. Diagnose and recover

- **Deployment skipped** — Check the repository variable and confirm the event targets main outside a pull request.
- **AssumeRoleWithWebIdentity denied** — Compare the provider audience and exact subject including capitalization and IDs. Correct SUBJECT and repeat the stack deployment. Keep the trust condition scoped to main.
- **Smoke test failed** — Check the run and CloudWatch log group /aws/lambda/cicd-greeting. The function may already be serving the new code. This exercise has no automatic rollback. Revert the offending change through a new pull request and merge it to deploy the corrected commit. Rerunning an old commit is blocked when main has moved.

## 6. Clean up

Remove AWS_ROLE_ARN from GitHub and let any deployment finish. In the same sandbox account and region, delete the tutorial resources, including their logs.

```sh
aws cloudformation delete-stack --stack-name cicd-greeting --region us-west-2
aws cloudformation wait stack-delete-complete --stack-name cicd-greeting --region us-west-2
```

Keep shared identity providers. If you created a provider exclusively for this exercise and confirmed no other roles rely on it, remove it in IAM.

For more detail, see the [AWS credentials action](https://github.com/aws-actions/configure-aws-credentials) and [Python Lambda runtimes](https://docs.aws.amazon.com/lambda/latest/dg/lambda-python.html).
