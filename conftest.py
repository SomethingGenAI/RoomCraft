"""Keep every test away from real cloud credentials.

boto3 otherwise finds the developer's AWS CLI login (~/.aws) on its own, so a test whose
settings have no Bedrock key would still send real, billed requests. Tests that need a
Bedrock client pass a fake client or an explicit test key instead.
"""

import os

for _name in (
    "AWS_PROFILE",
    "AWS_DEFAULT_PROFILE",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_BEARER_TOKEN_BEDROCK",
):
    os.environ.pop(_name, None)
os.environ["AWS_CONFIG_FILE"] = os.devnull
os.environ["AWS_SHARED_CREDENTIALS_FILE"] = os.devnull
os.environ["AWS_EC2_METADATA_DISABLED"] = "true"
