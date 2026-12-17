#!/bin/bash
set -e

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

STACK_NAME="stockfundamentalanalysis"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"

echo "=== Cleaning up stockfundamentalanalysis deployment ==="
echo ""

REPORT_BUCKET=$(aws cloudformation list-stack-resources \
  --stack-name "$STACK_NAME" \
  --region "$REGION" \
  --query "StackResourceSummaries[?LogicalResourceId=='ReportBucket'].PhysicalResourceId" \
  --output text 2>/dev/null || true)

if [ -n "$REPORT_BUCKET" ] && [ "$REPORT_BUCKET" != "None" ]; then
  echo "Emptying report bucket: $REPORT_BUCKET"
  aws s3 rm "s3://$REPORT_BUCKET" --recursive --region "$REGION" || true
  aws s3 rb "s3://$REPORT_BUCKET" --force --region "$REGION" || true
fi

echo "Deleting stack '$STACK_NAME'..."
sam delete \
  --stack-name "$STACK_NAME" \
  --region "$REGION" \
  --no-prompts

echo ""
echo "=== Cleanup complete. ==="
