import asyncio
import json
import os
import time
import uuid
from datetime import datetime, timezone

import boto3

from agents.orchestrator import generate_report_html_async, generate_report_json_async

TABLE_NAME = os.environ.get("JOB_TABLE_NAME")
QUEUE_URL = os.environ.get("JOB_QUEUE_URL")
REGION = os.environ.get("AWS_REGION", "us-east-1")


def _dynamo_table():
    if not TABLE_NAME:
        raise RuntimeError("JOB_TABLE_NAME is not configured.")
    return boto3.resource("dynamodb", region_name=REGION).Table(TABLE_NAME)


def _sqs_client():
    if not QUEUE_URL:
        raise RuntimeError("JOB_QUEUE_URL is not configured.")
    return boto3.client("sqs", region_name=REGION)


def _success_response(body, content_type="application/json", status_code=200):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": content_type,
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "OPTIONS, POST, GET",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
        },
        "body": body,
    }


def _error_response(message: str, status_code: int = 400):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps({"error": message}),
    }


def _create_job_record(job_id: str, symbol: str, report_format: str):
    now = datetime.now(timezone.utc).isoformat()
    item = {
        "job_id": job_id,
        "status": "queued",
        "symbol": symbol,
        "format": report_format,
        "created_at": now,
        "updated_at": now,
        "ttl": int(time.time()) + 86400,
    }
    _dynamo_table().put_item(Item=item)
    return item


def _update_job(job_id: str, **updates):
    table = _dynamo_table()
    payload = {"updated_at": datetime.now(timezone.utc).isoformat()}
    payload.update(updates)
    table.update_item(
        Key={"job_id": job_id},
        UpdateExpression="SET " + ", ".join(f"#{k} = :{k}" for k in payload.keys()),
        ExpressionAttributeNames={f"#{k}": k for k in payload.keys()},
        ExpressionAttributeValues={f":{k}": v for k, v in payload.items()},
    )


def _parse_payload(event):
    if isinstance(event, str):
        return json.loads(event)
    body = event.get("body") or {}
    if isinstance(body, str):
        return json.loads(body)
    return body or event


async def _run_analysis(symbol: str, report_format: str):
    symbol = (symbol or "").strip()
    if not symbol:
        raise ValueError("Please provide a stock symbol or company name.")
    if report_format == "html":
        return await generate_report_html_async(symbol)
    return await generate_report_json_async(symbol)


def _handle_submit_api(event):
    payload = _parse_payload(event)
    symbol = str(payload.get("symbol") or payload.get("company") or payload.get("ticker") or "").strip()
    report_format = str(payload.get("format") or "json").lower()

    if report_format not in {"json", "html"}:
        return _error_response("format must be 'json' or 'html'", 400)

    job_id = uuid.uuid4().hex
    _create_job_record(job_id, symbol, report_format)
    _sqs_client().send_message(
        QueueUrl=QUEUE_URL,
        MessageBody=json.dumps({"job_id": job_id, "symbol": symbol, "format": report_format}),
    )

    return _success_response(
        json.dumps({
            "job_id": job_id,
            "status": "queued",
            "poll_url": f"/jobs/{job_id}",
            "message": "Your analysis has been queued. Poll the job status URL until it is complete.",
        }),
        status_code=202,
    )


def _handle_poll_api(event):
    path_params = event.get("pathParameters") or {}
    job_id = path_params.get("job_id")
    if not job_id:
        return _error_response("job_id is required", 400)

    item = _dynamo_table().get_item(Key={"job_id": job_id}).get("Item")
    if not item:
        return _error_response("job not found", 404)

    result = item.get("result")
    response = {
        "job_id": item["job_id"],
        "status": item.get("status", "unknown"),
        "symbol": item.get("symbol"),
        "format": item.get("format"),
        "created_at": item.get("created_at"),
        "updated_at": item.get("updated_at"),
    }
    if result is not None:
        response["result"] = result
    if item.get("error"):
        response["error"] = item.get("error")

    return _success_response(json.dumps(response))


def _process_job(job_id: str, symbol: str, report_format: str):
    _update_job(job_id, status="running")
    try:
        result = asyncio.run(_run_analysis(symbol, report_format))
        _update_job(job_id, status="completed", result=result)
    except Exception as exc:
        _update_job(job_id, status="failed", error=str(exc))


def lambda_handler(event, context):
    try:
        if "Records" in event:
            for record in event["Records"]:
                body = json.loads(record.get("body") or "{}")
                job_id = body.get("job_id")
                symbol = body.get("symbol")
                report_format = str(body.get("format") or "json").lower()
                if job_id and symbol:
                    _process_job(job_id, symbol, report_format)
            return {"statusCode": 200, "body": json.dumps({"status": "ok"})}

        if event.get("httpMethod") == "GET":
            return _handle_poll_api(event)

        return _handle_submit_api(event)

    except ValueError as exc:
        return _error_response(str(exc), 400)
    except Exception as exc:
        return _error_response(f"Analysis failed: {str(exc)}", 500)
