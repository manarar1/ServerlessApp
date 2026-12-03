
import json
import pytest
import boto3
from moto import mock_aws


@pytest.fixture
def employee_table(monkeypatch):

    monkeypatch.setenv("TABLE_NAME", "Employees")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-2")
    monkeypatch.setenv("AWS_REGION", "us-east-2")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")

    with mock_aws():

        dynamodb = boto3.resource(
            "dynamodb",
            region_name="us-east-2"
        )

        table = dynamodb.create_table(
            TableName="Employees",
            KeySchema=[
                {
                    "AttributeName": "employeeId",
                    "KeyType": "HASH"
                }
            ],
            AttributeDefinitions=[
                {
                    "AttributeName": "employeeId",
                    "AttributeType": "S"
                }
            ],
            BillingMode="PAY_PER_REQUEST"
        )

        import app
        monkeypatch.setattr(app, "table", table)

        yield app


def test_create_employee(employee_table):

    event = {
        "routeKey": "POST /employees",
        "body": json.dumps({
            "firstName": "John",
            "lastName": "Smith",
            "email": "john@example.com",
            "department": "IT"
        })
    }

    response = employee_table.lambda_handler(event, None)

    assert response["statusCode"] == 201

    body = json.loads(response["body"])

    assert body["firstName"] == "John"
    assert "employeeId" in body


def test_missing_required_fields(employee_table):

    event = {
        "routeKey": "POST /employees",
        "body": json.dumps({
            "firstName": "John"
        })
    }

    response = employee_table.lambda_handler(event, None)

    assert response["statusCode"] == 400
