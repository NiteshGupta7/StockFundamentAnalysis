#!/bin/bash
set -e

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

STACK_NAME="stockfundamentalanalysis"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"

MACHINE_ARCH=$(uname -m)
if [ "$MACHINE_ARCH" = "arm64" ] || [ "$MACHINE_ARCH" = "aarch64" ]; then
  LAMBDA_ARCH="arm64"
else
  LAMBDA_ARCH="x86_64"
fi

echo "=== Deploying Stock Fundamental Analysis to AWS Lambda ==="
echo ""

echo "Checking prerequisites..."

if ! command -v sam &> /dev/null; then
  echo "ERROR: AWS SAM CLI is not installed."
  exit 1
fi

if ! command -v docker &> /dev/null; then
  echo "ERROR: Docker is not installed."
  exit 1
fi

if ! docker info &> /dev/null; then
  echo "ERROR: Docker is not running. Start Docker and try again."
  exit 1
fi

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text 2>/dev/null) || {
  echo "ERROR: AWS credentials not configured. Run 'aws configure' first."
  exit 1
}

echo "  Account: $ACCOUNT_ID"
echo "  Region:  $REGION"
echo "  Arch:    $LAMBDA_ARCH"
echo "  SAM CLI: $(sam --version)"
echo ""

echo "Step 1: Building the Lambda container image..."
rm -rf .aws-sam 2>/dev/null || true
sam build --use-container

echo ""
echo "Step 2: Packaging and deploying..."
sam package \
  --template-file .aws-sam/build/template.yaml \
  --output-template-file packaged.yaml \
  --resolve-s3 \
  --resolve-image-repos \
  --region $REGION

sam deploy \
  --template-file packaged.yaml \
  --stack-name $STACK_NAME \
  --capabilities CAPABILITY_IAM \
  --resolve-image-repos \
  --resolve-s3 \
  --region $REGION \
  --parameter-overrides Architecture=$LAMBDA_ARCH \
  --no-confirm-changeset \
  --no-fail-on-empty-changeset

echo ""
echo "=== Deployment complete ==="

API_ENDPOINT=$(aws cloudformation describe-stacks \
  --stack-name $STACK_NAME \
  --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" \
  --output text \
  --region $REGION)

echo "API Endpoint: $API_ENDPOINT"
echo ""
echo "Use it like this:"
echo "  curl -X POST $API_ENDPOINT -H 'Content-Type: application/json' -d '{\"symbol\":\"AAPL\",\"format\":\"json\"}'"
echo ""
echo "Then poll:"
echo "  curl $API_ENDPOINT/jobs/<job_id>"
