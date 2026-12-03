
import json
import os
import uuid
import logging

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize DynamoDB
dynamodb = boto3.resource("dynamodb")

# Read environment variable safely
TABLE_NAME = os.environ.get("TABLE_NAME")

# Initialize table only when configured
table = dynamodb.Table(TABLE_NAME) if TABLE_NAME else None


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(body)
    }


def lambda_handler(event, context):

    try:
        route = event.get("routeKey")
        path_params = event.get("pathParameters") or {}

        # CREATE EMPLOYEE
        if route == "POST /employees":

            body = json.loads(event.get("body") or "{}")

            required = [
                "firstName",
                "lastName",
                "email",
                "department"
            ]

            if not all(body.get(field) for field in required):
                return response(400, {
                    "message": "Missing required fields"
                })

            employee = {
                "employeeId": str(uuid.uuid4()),
                "firstName": body["firstName"],
                "lastName": body["lastName"],
                "email": body["email"],
                "department": body["department"],
                "jobTitle": body.get("jobTitle", "")
            }

            table.put_item(
                Item=employee,
                ConditionExpression="attribute_not_exists(employeeId)"
            )

            return response(201, employee)

        # GET ALL EMPLOYEES
        elif route == "GET /employees":

            result = table.scan(Limit=100)

            return response(200, {
                "employees": result.get("Items", []),
                "nextPage": result.get("LastEvaluatedKey")
            })

        # GET EMPLOYEE BY ID
        elif route == "GET /employees/{employeeId}":

            employee_id = path_params.get("employeeId")

            result = table.get_item(
                Key={"employeeId": employee_id}
            )

            employee = result.get("Item")

            if not employee:
                return response(404, {
                    "message": "Employee not found"
                })

            return response(200, employee)

        # UPDATE EMPLOYEE
        elif route == "PUT /employees/{employeeId}":

            employee_id = path_params.get("employeeId")
            body = json.loads(event.get("body") or "{}")

            required = [
                "firstName",
                "lastName",
                "email",
                "department"
            ]

            if not all(body.get(field) for field in required):
                return response(400, {
                    "message": "Missing required fields"
                })

            employee = {
                "employeeId": employee_id,
                "firstName": body["firstName"],
                "lastName": body["lastName"],
                "email": body["email"],
                "department": body["department"],
                "jobTitle": body.get("jobTitle", "")
            }

            table.put_item(
                Item=employee,
                ConditionExpression="attribute_exists(employeeId)"
            )

            return response(200, {
                "message": "Employee updated",
                "employee": employee
            })

        # DELETE EMPLOYEE
        elif route == "DELETE /employees/{employeeId}":

            employee_id = path_params.get("employeeId")

            table.delete_item(
                Key={"employeeId": employee_id},
                ConditionExpression="attribute_exists(employeeId)"
            )

            return response(200, {
                "message": "Employee deleted",
                "employeeId": employee_id
            })

        return response(404, {
            "message": "Route not found"
        })

    except ClientError as error:

        error_code = error.response["Error"]["Code"]

        if error_code == "ConditionalCheckFailedException":
            return response(404, {
                "message": "Employee not found or already exists"
            })

        logger.exception("DynamoDB operation failed")

        return response(500, {
            "message": "Internal server error"
        })

    except (ValueError, TypeError, KeyError):
        return response(400, {
            "message": "Invalid request"
        })

    except Exception:
        logger.exception("Unexpected application error")

        return response(500, {
            "message": "Internal server error"
        })
