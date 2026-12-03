
import json
import pytest
import boto3

from moto import mock_aws
import app

@pytest.fixture
def employee_table(monkeypatch):

    monkeypatch.setenv("TABLE_NAME", "Employees")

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
            "department": "Technology"
        })
    }

    result = employee_table.lambda_handler(event, None)

    assert result["statusCode"] == 201

    employee = json.loads(result["body"])

    assert employee["firstName"] == "John"
    assert employee["employeeId"]


def test_missing_required_fields(employee_table):

    event = {
        "routeKey": "POST /employees",
        "body": json.dumps({
            "firstName": "John"
        })
    }

    result = employee_table.lambda_handler(event, None)

    assert result["statusCode"] == 400
