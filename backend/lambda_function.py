import json
import boto3
import base64
import uuid
from datetime import datetime

# Initialize Clients
s3 = boto3.client('s3')
bedrock = boto3.client('bedrock-runtime')
dynamodb = boto3.resource('dynamodb')

TABLE_NAME = "ReceiptsProcessed"
MODEL_ID = "anthropic.claude-3-sonnet-20240229-v1:0"

def lambda_handler(event, context):
    try:
        # 1. Get Bucket and File Name from Event
        record = event['Records'][0]
        bucket_name = record['s3']['bucket']['name']
        file_key = record['s3']['object']['key']
        
        print(f"Processing image: {file_key}")

        # 2. Download Image from S3
        s3_response = s3.get_object(Bucket=bucket_name, Key=file_key)
        image_bytes = s3_response['Body'].read()
        
        # 3. Encode Image to Base64 (Required for Bedrock)
        encoded_image = base64.b64encode(image_bytes).decode('utf-8')
        
        # 4. Create the Prompt
        # We ask for JSON specifically so we can save it easily
        prompt_text = """
        Analyze this receipt image. Extract the following details and return ONLY a valid JSON object. Do not include any conversational text.
        
        JSON Keys required:
        - vendor_name (string)
        - date (string, format YYYY-MM-DD, estimate if blurry)
        - total_amount (string, e.g. "$12.50")
        - category (choose one: Food, Travel, Office, Other)
        """

        # 5. Construct Payload for Claude 3 Vision
        payload = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1000,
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
                            "text": prompt_text
                        }
                    ]
                }
            ]
        }

        # 6. Call Bedrock
        response = bedrock.invoke_model(
            modelId=MODEL_ID,
            body=json.dumps(payload)
        )
        
        # 7. Parse Response
        result = json.loads(response['body'].read())
        ai_text = result['content'][0]['text']
        print("Raw AI Output:", ai_text)
        
        # Extract the JSON from the text (Handle cases where AI adds markdown backticks)
        json_str = ai_text.replace("```json", "").replace("```", "").strip()
        data = json.loads(json_str)
        
        # 8. Save to DynamoDB
        table = dynamodb.Table(TABLE_NAME)
        
        item = {
            'receipt_id': str(uuid.uuid4()), # Generate unique ID
            'image_file': file_key,
            'upload_time': str(datetime.now()),
            'vendor': data.get('vendor_name', 'Unknown'),
            'date': data.get('date', 'Unknown'),
            'amount': data.get('total_amount', '0.00'),
            'category': data.get('category', 'Other')
        }
        
        table.put_item(Item=item)
        
        return {
            'statusCode': 200,
            'body': json.dumps("Receipt Processed and Saved!")
        }

    except Exception as e:
        print(f"Error: {str(e)}")
        return {'statusCode': 500, 'body': str(e)}