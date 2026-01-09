"""
GCS Helper Module for ML Service
Handles downloading model weights and feature cache from GCS
"""

import os
import tempfile
from pathlib import Path
from google.cloud import storage
from typing import Optional

BUCKET_NAME = os.environ.get("GCS_BUCKET_NAME")
SERVICE_ACCOUNT_KEY = os.environ.get("GCS_SERVICE_ACCOUNT_KEY", 
                                     "../../plantcare-ai-479511-5cbaf3570e86.json")

# Cache directory for downloaded files
CACHE_DIR = Path(__file__).parent.parent / ".gcs_cache"
CACHE_DIR.mkdir(exist_ok=True)


def get_gcs_client():
    """Get GCS client with service account authentication."""
    if SERVICE_ACCOUNT_KEY and os.path.exists(SERVICE_ACCOUNT_KEY):
        return storage.Client.from_service_account_json(SERVICE_ACCOUNT_KEY)
    elif os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        return storage.Client.from_service_account_json(os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"))
    else:
        # Try default credentials (if running on GCP)
        return storage.Client()


def download_from_gcs(blob_name: str, local_path: Optional[Path] = None) -> Path:
    """
    Download a file from GCS to local cache.
    """
    if not BUCKET_NAME:
        raise ValueError("GCS_BUCKET_NAME environment variable not set")
    
    if local_path is None:
        local_path = CACHE_DIR / Path(blob_name).name
    
    # Check if already cached and up-to-date
    if local_path.exists():
        try:
            client = get_gcs_client()
            bucket = client.bucket(BUCKET_NAME)
            blob = bucket.blob(blob_name)
            
            # Check if remote is newer
            blob.reload()
            remote_time = blob.updated
            local_time = Path(local_path).stat().st_mtime
            
            if remote_time.timestamp() <= local_time:
                return local_path
        except Exception:
            # If check fails, proceed with download
            pass
    
    # Download file
    client = get_gcs_client()
    bucket = client.bucket(BUCKET_NAME)
    blob = bucket.blob(blob_name)
    
    local_path.parent.mkdir(parents=True, exist_ok=True)
    blob.download_to_filename(str(local_path))
    
    return local_path


def get_gcs_path(blob_name: str) -> str:
    """Get GCS path (gs://bucket/blob_name)."""
    if not BUCKET_NAME:
        raise ValueError("GCS_BUCKET_NAME environment variable not set")
    return f"gs://{BUCKET_NAME}/{blob_name}"


def download_file(blob_name: str, local_path: str) -> str:
    """
    Download a file from GCS to a specific local path.
    
    Args:
        blob_name: GCS blob path (e.g., "training/new_species/monstera/image.jpg")
        local_path: Full local path to save the file to
        
    Returns:
        The local path where file was saved
    """
    if not BUCKET_NAME:
        raise ValueError("GCS_BUCKET_NAME environment variable not set")
    
    client = get_gcs_client()
    bucket = client.bucket(BUCKET_NAME)
    blob = bucket.blob(blob_name)
    
    # Create parent directory if needed
    Path(local_path).parent.mkdir(parents=True, exist_ok=True)
    
    blob.download_to_filename(local_path)
    return local_path


def upload_to_gcs(local_path: Path, blob_name: str) -> str:
    """
    Upload a local file to GCS.
    
    Args:
        local_path: Path to local file
        blob_name: GCS blob path (e.g., "models/resnet50_experimental.tar")
    
    Returns:
        GCS path (gs://bucket/blob_name)
    """
    if not BUCKET_NAME:
        raise ValueError("GCS_BUCKET_NAME environment variable not set")
    
    client = get_gcs_client()
    bucket = client.bucket(BUCKET_NAME)
    blob = bucket.blob(blob_name)
    
    blob.upload_from_filename(str(local_path))
    
    return get_gcs_path(blob_name)


def file_exists_in_gcs(blob_name: str) -> bool:
    """Check if a file exists in GCS."""
    if not BUCKET_NAME:
        return False
    
    try:
        client = get_gcs_client()
        bucket = client.bucket(BUCKET_NAME)
        blob = bucket.blob(blob_name)
        return blob.exists()
    except Exception:
        return False


GCS_CHECKPOINT_PREFIX = "models"


def download_checkpoint(version_type: str, get_checkpoint_path_fn, verbose: bool = True) -> Path:
    """
    Download a model checkpoint from GCS if not cached locally.
    """
    gcs_blob_path = get_checkpoint_path_fn(version_type)
    if not gcs_blob_path:
        raise FileNotFoundError(f"No checkpoint path found in database for {version_type}")
    
    local_path = CACHE_DIR / Path(gcs_blob_path).name
    
    # Check if already cached
    if local_path.exists():
        if verbose:
            print(f"  Using cached {version_type} checkpoint: {local_path.name}")
        return local_path
    
    # Download from GCS
    if not file_exists_in_gcs(gcs_blob_path):
        raise FileNotFoundError(f"Checkpoint not found: {gcs_blob_path}")
    
    if verbose:
        print(f"  Downloading {version_type} checkpoint")
    downloaded_path = download_from_gcs(gcs_blob_path, local_path)
    if verbose:
        print(f"  Downloaded to: {downloaded_path}")
    return downloaded_path


def upload_checkpoint(local_path: Path, version_type: str, set_checkpoint_path_fn, verbose: bool = True) -> str:
    """
    Upload a checkpoint to GCS and update database.
    """
    blob_name = f"{GCS_CHECKPOINT_PREFIX}/resnet50_{version_type}.tar"
    
    if verbose:
        print(f"  Uploading {version_type} checkpoint...")
    gcs_path = upload_to_gcs(local_path, blob_name)
    if verbose:
        print(f"  Uploaded to: {gcs_path}")
    
    set_checkpoint_path_fn(version_type, blob_name)
    if verbose:
        print(f"  Updated checkpoint_path for {version_type}")
    
    return gcs_path


def download_training_images(gcs_paths: list, local_dir: Path, verbose: bool = True) -> list:
    """
    Download training images from GCS to local directory.
    
    Args:
        gcs_paths: List of GCS blob paths (e.g., "training/new_species/monstera/img.jpg")
        local_dir: Local directory to download to
        verbose: Whether to print progress
        
    Returns:
        List of local file paths
    """
    if not BUCKET_NAME:
        raise ValueError("GCS_BUCKET_NAME environment variable not set")
    
    local_dir.mkdir(parents=True, exist_ok=True)
    client = get_gcs_client()
    bucket = client.bucket(BUCKET_NAME)
    
    local_paths = []
    for i, gcs_path in enumerate(gcs_paths):
        if verbose and (i + 1) % 10 == 0:
            print(f"  Downloading images: {i + 1}/{len(gcs_paths)}")
        
        # Preserve filename from GCS path
        filename = Path(gcs_path).name
        local_path = local_dir / filename
        
        try:
            blob = bucket.blob(gcs_path)
            blob.download_to_filename(str(local_path))
            local_paths.append(local_path)
        except Exception as e:
            if verbose:
                print(f"  Warning: Failed to download {gcs_path}: {e}")
    
    if verbose:
        print(f"  Downloaded {len(local_paths)}/{len(gcs_paths)} images")
    
    return local_paths


def list_blobs_with_prefix(prefix: str) -> list:
    """
    List all blobs in GCS with a given prefix.
    
    Args:
        prefix: GCS path prefix (e.g., "training/new_species/monstera/")
        
    Returns:
        List of blob names
    """
    if not BUCKET_NAME:
        return []
    
    try:
        client = get_gcs_client()
        bucket = client.bucket(BUCKET_NAME)
        blobs = bucket.list_blobs(prefix=prefix)
        return [blob.name for blob in blobs]
    except Exception:
        return []

