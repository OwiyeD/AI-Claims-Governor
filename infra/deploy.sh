#!/usr/bin/env bash
# Convenience wrapper for steps 2-3 in infra/README.md: build+push the backend
# image, build+sync the frontend, invalidate CloudFront. Assumes the stack
# from `aws cloudformation deploy --template-file infra/cloudformation.yaml`
# already exists. Run from the repository root.
set -euo pipefail

STACK_NAME="${1:-claimgov-ai}"
REGION="${AWS_REGION:-$(aws configure get region)}"

if [ -z "$REGION" ]; then
  echo "No region set. Pass AWS_REGION=... or configure a default region." >&2
  exit 1
fi

echo "Reading outputs from stack '$STACK_NAME' in $REGION..."
output() {
  aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --region "$REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" \
    --output text
}

ECR_URI="$(output EcrRepositoryUri)"
BUCKET="$(output FrontendBucketName)"
DISTRIBUTION_ID="$(output CloudFrontDistributionId)"
CLUSTER="$(output EcsClusterName)"
SERVICE="$(output EcsServiceName)"
APP_URL="$(output AppUrl)"

echo "== Backend: build + push + redeploy =="
aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "${ECR_URI%/*}"
docker build -t "$ECR_URI:latest" -f backend/Dockerfile .
docker push "$ECR_URI:latest"
aws ecs update-service --cluster "$CLUSTER" --service "$SERVICE" --force-new-deployment --region "$REGION" >/dev/null
echo "Waiting for the ECS service to stabilize..."
aws ecs wait services-stable --cluster "$CLUSTER" --services "$SERVICE" --region "$REGION"

echo "== Frontend: build + sync + invalidate =="
(cd frontend && npm install && npm run build)
aws s3 sync frontend/dist/ "s3://$BUCKET" --delete --region "$REGION"
aws cloudfront create-invalidation --distribution-id "$DISTRIBUTION_ID" --paths "/*" >/dev/null

echo
echo "Done. App URL: $APP_URL"
