import os, boto3

S3 = boto3.client('s3')
CF = boto3.client('cloudfront')
BUCKET = os.environ['ARTIFACTS_BUCKET']

def handler(event, context):
    bundle_uri = event['render_bundle']
    
    # Extract run ID and create public path
    run_id = bundle_uri.split('runs/')[1].split('/')[0]
    
    # Copy files to public location (simulate CloudFront invalidation)
    try:
        # List all files in the render bundle
        prefix = f"runs/{run_id}/render_bundle/"
        response = S3.list_objects_v2(Bucket=BUCKET, Prefix=prefix)
        
        files_published = []
        for obj in response.get('Contents', []):
            source_key = obj['Key']
            filename = source_key.split('/')[-1]
            
            # Copy to public location
            public_key = f"public/{run_id}/{filename}"
            S3.copy_object(
                Bucket=BUCKET,
                CopySource={'Bucket': BUCKET, 'Key': source_key},
                Key=public_key,
                MetadataDirective='COPY'
            )
            files_published.append(filename)
        
        # Generate preview URL (in real implementation, this would be CloudFront)
        preview_url = f"https://preview.sitepilot.example.com/{run_id}/"
        
        # In production, you would invalidate CloudFront here:
        # CF.create_invalidation(
        #     DistributionId='YOUR_DISTRIBUTION_ID',
        #     InvalidationBatch={
        #         'Paths': {'Quantity': 1, 'Items': [f'/{run_id}/*']},
        #         'CallerReference': str(int(time.time()))
        #     }
        # )
        
        return {
            "preview_url": preview_url,
            "render_bundle": bundle_uri,
            "files_published": files_published,
            "public_path": f"s3://{BUCKET}/public/{run_id}/"
        }
        
    except Exception as e:
        return {
            "error": f"Failed to publish: {str(e)}",
            "render_bundle": bundle_uri
        }
