# ReceiptRonin: Multi-Modal AI Expense Tracker 🧾👁️

![AWS](https://img.shields.io/badge/AWS-S3_Lambda_DynamoDB-orange)
![AI](https://img.shields.io/badge/Bedrock-Claude_3_Vision-violet)
![Status](https://img.shields.io/badge/Status-Complete-green)

## Project Overview
**ReceiptRonin** is a serverless application that demonstrates **Multi-Modal AI**. It uses computer vision to automate data entry. Users upload raw images of receipts to S3, and an AI Agent extracts structured data (Vendor, Date, Amount) and saves it to a DynamoDB database.

## Architecture
![Architecture](architecture.png)

1.  **Ingest:** User uploads `receipt.jpg` to Amazon S3.
2.  **Trigger:** S3 Event invokes Lambda.
3.  **Vision Analysis:** Lambda sends the image (Base64 encoded) to **Claude 3 Sonnet** via Bedrock.
4.  **Data Extraction:** The LLM identifies key fields (Vendor, Total, Category).
5.  **Storage:** Structured JSON data is persisted in **Amazon DynamoDB**.

## Technical Stack
* **AWS Services:** Lambda, S3, DynamoDB, IAM.
* **AI Model:** Anthropic Claude 3 Sonnet (Vision Capability).
* **Language:** Python 3.12 (Boto3).

## Key Code Feature: Vision Payload
The critical part of this project is properly formatting the image payload for the Bedrock API:

```python
payload = {
    "messages": [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg", 
                        "data": encoded_image
                    }
                },
                {
                    "type": "text",
                    "text": "Extract vendor, date, and total amount as JSON."
                }
            ]
        }
    ]
}