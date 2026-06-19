"""Quick connectivity check for MongoDB Atlas + AWS S3 (no AI credits spent)."""
from app.db import mongo
from app.services import storage
from app.core.config import settings


def main():
    try:
        mongo.get_client().admin.command("ping")
        print("MONGO ATLAS: connected ->", mongo.get_database().name)
    except Exception as e:  # noqa: BLE001
        print("MONGO ATLAS FAILED:", repr(e)[:300])

    try:
        storage._s3.head_bucket(Bucket=settings.S3_BUCKET)
        print("S3: bucket reachable ->", settings.S3_BUCKET, settings.S3_REGION)
    except Exception as e:  # noqa: BLE001
        print("S3 head_bucket:", repr(e)[:300])


if __name__ == "__main__":
    main()
