# ClaimGov AI -- AWS deployment

`cloudformation.yaml` provisions the infrastructure only: a VPC, an ECS Fargate service running the FastAPI
backend behind an ALB, an EFS volume for the SQLite file, an ECR repository, an S3 bucket for the React build, and
one CloudFront distribution that serves the frontend by default and routes `/api/*` to the backend. It does not
build or push any application code -- that's the manual/scripted steps below, run once after the stack exists.

Everything lives behind a single CloudFront URL (from the stack's `AppUrl` output), so there's no CORS
configuration to manage and no backend URL to bake into the frontend build.

## Prerequisites

- AWS CLI configured with credentials that can create the resources above.
- Docker, for building the backend image.
- Node.js, for building the frontend (already required for local dev).

## 1. Create the stack

```bash
aws cloudformation deploy \
  --template-file infra/cloudformation.yaml \
  --stack-name claimgov-ai \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides EnvironmentName=claimgov
```

This takes a few minutes (mostly the EFS mount targets and the ALB). **The ECS service will fail to start tasks
at first** -- the ECR repository is empty until step 2, so this is expected, not a bug. CloudFormation still
reports the stack as `CREATE_COMPLETE` since the service itself was created successfully; only its tasks are
failing to pull an image.

Grab the outputs once it's done:

```bash
aws cloudformation describe-stacks --stack-name claimgov-ai --query "Stacks[0].Outputs"
```

You'll need `EcrRepositoryUri`, `FrontendBucketName`, `CloudFrontDistributionId`, `EcsClusterName`,
`EcsServiceName`, and `AppUrl` for the steps below.

## 2. Build and push the backend image

From the repository root (the Dockerfile expects this as its build context, since it needs both
`requirements.txt` and `backend/`):

```bash
ECR_URI=<EcrRepositoryUri from the outputs>
REGION=<your region>

aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "${ECR_URI%/*}"
docker build -t "$ECR_URI:latest" -f backend/Dockerfile .
docker push "$ECR_URI:latest"

aws ecs update-service \
  --cluster <EcsClusterName> \
  --service <EcsServiceName> \
  --force-new-deployment
```

Wait for the service to stabilize (`aws ecs wait services-stable --cluster ... --services ...`), then confirm:

```bash
curl https://<CloudFront domain from AppUrl>/api/health
# {"status":"ok"}
```

## 3. Build and deploy the frontend

```bash
cd frontend
npm install   # first time only
npm run build

aws s3 sync dist/ "s3://<FrontendBucketName>" --delete
aws cloudfront create-invalidation --distribution-id <CloudFrontDistributionId> --paths "/*"
```

The frontend build doesn't need `VITE_API_BASE` set for this deploy -- it defaults to a relative `/api/...` path,
which CloudFront routes to the backend on the same domain.

## 4. Open the app

Visit the `AppUrl` output (a `https://xxxxxxxx.cloudfront.net` URL). That's the whole app: the React frontend and
the FastAPI backend, both behind one domain, no CORS.

## Redeploying after a code change

- **Backend change**: repeat step 2 (rebuild, push, `update-service --force-new-deployment`).
- **Frontend change**: repeat step 3 (rebuild, `s3 sync`, invalidate).

## Known limitations of this setup (by design, for a demo)

- **SQLite on EFS, single task, no auto-scaling.** This was a deliberate choice to avoid rewriting `backend/db.py`
  against RDS/DynamoDB. It does *not* tolerate scaling the ECS service beyond 1 task -- concurrent writers to the
  same SQLite file over NFS risk corruption. If this ever needs to scale, migrate the data layer first.
- **No NAT Gateway** -- the Fargate task has a public IP directly (public subnets only), which is what let this
  template skip ~$32/mo of NAT cost. Less isolated than a private-subnet design, acceptable for a prototype.
- **No custom domain / ACM cert** -- everything runs on default AWS endpoints (`*.cloudfront.net`,
  `*.elb.amazonaws.com`). Add a Route 53 hosted zone + ACM cert + distribution `Aliases` if you need a branded
  domain later.
- **No CI/CD.** Every deploy above is a manual command. Wiring up CodePipeline/CodeBuild (or GitHub Actions) to
  automate steps 2--3 is a reasonable next step but was explicitly out of scope for this template.

## Tearing it down

```bash
# Empty the S3 bucket first -- CloudFormation won't delete a non-empty bucket.
aws s3 rm "s3://<FrontendBucketName>" --recursive
aws cloudformation delete-stack --stack-name claimgov-ai
```
