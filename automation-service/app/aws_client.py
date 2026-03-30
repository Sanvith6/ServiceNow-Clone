import os
import random
import re
from datetime import UTC, datetime
from uuid import uuid4


def _mock_instance_id() -> str:
    suffix = random.randint(100000, 999999)
    return f"i-mock{suffix}"


def _build_bucket_name(ticket_id: str) -> str:
    normalized_ticket_id = re.sub(r"[^a-z0-9-]", "-", ticket_id.lower()).strip("-")
    random_suffix = uuid4().hex[:10]
    return f"servicenow-{normalized_ticket_id}-{random_suffix}"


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
                    {"Key": "Name", "Value": "Auto-server"},
                    {"Key": "CreatedAt", "Value": datetime.now(UTC).isoformat()},
                ],
            }
        ],
    )
    return response["Instances"][0]["InstanceId"]


def create_bucket(ticket_id: str) -> str:
    bucket_name = _build_bucket_name(ticket_id)
    use_aws = os.getenv("USE_AWS", "false").lower() == "true"
    if not use_aws:
        return bucket_name

    region = os.getenv("AWS_REGION", "us-east-1")

    import boto3

    s3 = boto3.client("s3", region_name=region)
    params = {"Bucket": bucket_name}
    if region != "us-east-1":
        params["CreateBucketConfiguration"] = {"LocationConstraint": region}

    s3.create_bucket(**params)
    s3.put_bucket_tagging(
        Bucket=bucket_name,
        Tagging={
            "TagSet": [
                {"Key": "Name", "Value": bucket_name},
                {"Key": "CreatedAt", "Value": datetime.now(UTC).isoformat()},
            ]
        },
    )
    return bucket_name
