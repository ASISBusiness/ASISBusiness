#!/usr/bin/env bash
# Bitbucket OIDC credential bootstrap. Source this file once per pipeline step.
set -euo pipefail

: "\${AWS_OIDC_ROLE_ARN:?AWS_OIDC_ROLE_ARN is not set}"
: "\${BITBUCKET_STEP_OIDC_TOKEN:?BITBUCKET_STEP_OIDC_TOKEN is unavailable; enable oidc: true}"
: "\${AWS_DEFAULT_REGION:?AWS_DEFAULT_REGION is not set}"

TOKEN_FILE="\${BITBUCKET_CLONE_DIR:-$PWD}/.bitbucket-oidc-token-\${BITBUCKET_BUILD_NUMBER:-local}"
( umask 077; printf '%s' "$BITBUCKET_STEP_OIDC_TOKEN" > "$TOKEN_FILE" )
chmod 600 "$TOKEN_FILE"

export AWS_ROLE_ARN="$AWS_OIDC_ROLE_ARN"
export AWS_WEB_IDENTITY_TOKEN_FILE="$TOKEN_FILE"
export AWS_ROLE_SESSION_NAME="bb-\${BITBUCKET_BUILD_NUMBER:-local}"
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN

# This call both proves which identity was obtained and fails before any
# CloudFormation operation if the OIDC trust relationship is not valid.
aws sts get-caller-identity
