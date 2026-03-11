import os
import random
from datetime import UTC, datetime


def _mock_instance_id() -> str:
    suffix = random.randint(100000, 999999)
    return f"i-mock{suffix}"


def create_server(instance_type: str) -> str:
    use_aws = os.getenv("USE_AWS", "false").lower() == "true"
    if not use_aws:
        return _mock_instance_id()

    region = os.getenv("AWS_REGION", "us-east-1")
    ami_id = os.getenv("AWS_AMI_ID", "")
    if not ami_id:
        raise ValueError("AWS_AMI_ID must be set when USE_AWS=true")

    import boto3

    ec2 = boto3.client("ec2", region_name=region)
    response = ec2.run_instances(
        ImageId=ami_id,
        InstanceType=instance_type,
        MinCount=1,
        MaxCount=1,
        TagSpecifications=[
            {
                "ResourceType": "instance",
                "Tags": [
                    {"Key": "Name", "Value": "servicenow-automation"},
                    {"Key": "CreatedAt", "Value": datetime.now(UTC).isoformat()},
                ],
            }
        ],
    )
    return response["Instances"][0]["InstanceId"]
