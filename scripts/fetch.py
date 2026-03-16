#!/usr/bin/env python3
import argparse
import sys
import json
import logging
import re
import urllib.request
import urllib.error
import urllib.parse
from pathlib import Path
import zipfile
import time
import hashlib
import shutil

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

CACHE_DIR = Path.home() / "3gpp_spec_library"

def encode_version(doc_version: str) -> str:
    """Encode version X.Y.Z to 3GPP hex format (e.g. 17.9.0 -> h90)."""
    parts = doc_version.split(".")
    if len(parts) != 3:
        raise ValueError(f"Invalid version format: {doc_version}")
    
    try:
        x, y, z = [int(p) for p in parts]
    except ValueError:
        raise ValueError(f"Version parts must be numbers: {doc_version}")
    
    # X -> hex (16=g, 17=h, 18=i, 19=j...) but max version is usually represented by lowercase letter >9
    def dec_to_3gpp_char(n):
        if 0 <= n <= 9:
            return str(n)
        return chr(ord('a') + n - 10)
    
    return dec_to_3gpp_char(x) + dec_to_3gpp_char(y) + dec_to_3gpp_char(z)

def construct_ftp_url(spec_id: str, doc_version: str) -> str:
    """Construct the official FTP URL for the ZIP file."""
    # Handle "TS 29.500" or "38.101-1"
    m = re.search(r"(\d{2})\.(\d{3}(?:-\d+)?)", spec_id)
    if not m:
        raise ValueError(f"Invalid spec_id format: {spec_id}. Expected format like '29.500' or '38.101-1'")
    
    series = m.group(1)
    spec_num = f"{m.group(1)}.{m.group(2)}"
    spec_num_nodot = f"{m.group(1)}{m.group(2)}"
    
    # for 38.101-1, spec_num is 38.101-1, spec_num_nodot is 38101-1
    encoded_ver = encode_version(doc_version)
    filename = f"{spec_num_nodot}-{encoded_ver}.zip"
    
    url = f"https://www.3gpp.org/ftp/Specs/archive/{series}_series/{spec_num}/{filename}"
    return url

def download_with_retry(url: str, output_path: Path):
    """Download a file with exponential backoff and rate limiting."""
    headers = {'User-Agent': 'Mozilla/5.0 (OpenClaw Automation)'}
    req = urllib.request.Request(url, headers=headers)
    
    # Backoff: 1s, 2s, 4s
    delays = [1, 2, 4]
    
    for attempt, delay in enumerate(delays + [None]):
        try:
            logging.info(f"Downloading {url}...")
            with urllib.request.urlopen(req) as response:
                with open(output_path, 'wb') as f:
                    shutil.copyfileobj(response, f)
            logging.info(f"Downloaded to {output_path}")
            return
        except urllib.error.HTTPError as e:
            if e.code == 404:
                logging.error(f"File not found (404): {url}")
                sys.exit(1)
            elif attempt < len(delays):
                logging.warning(f"HTTP {e.code}. Retrying in {delay}s...")
                time.sleep(delay)
            else:
                logging.error(f"Download failed after retries: {e}")
                sys.exit(1)
        except Exception as e:
            if attempt < len(delays):
                logging.warning(f"Error {e}. Retrying in {delay}s...")
                time.sleep(delay)
            else:
                logging.error(f"Download failed after retries: {e}")
                sys.exit(1)

def extract_archive(zip_path: Path, extract_dir: Path) -> Path:
    """Extract the primary docx or pdf file from the ZIP."""
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        files = zip_ref.namelist()
        
        # Look for .docx or .doc first, then .pdf
        target_file = None
        for f in files:
            lf = f.lower()
            if (lf.endswith('.docx') or lf.endswith('.doc')) and not lf.startswith('~'):
                target_file = f
                break
        
        if not target_file:
            for f in files:
                if f.lower().endswith('.pdf'):
                    target_file = f
                    break
                    
        if not target_file:
            logging.error(f"No .doc, .docx, or .pdf found in {zip_path}. Available files: {files}")
            sys.exit(1)
            
        zip_ref.extract(target_file, extract_dir)
        return extract_dir / target_file

def main():
    parser = argparse.ArgumentParser(description="Fetch 3GPP Specification ZIP and extract document.")
    parser.add_argument("spec_id", help="Specification ID (e.g., 'TS 29.500' or '29.500')")
    parser.add_argument("doc_version", help="Document version (e.g., '17.9.0')")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    
    args = parser.parse_args()
    
    try:
        url = construct_ftp_url(args.spec_id, args.doc_version)
    except ValueError as e:
        logging.error(e)
        sys.exit(1)
        
    spec_clean = re.sub(r'[^0-9\.]', '', args.spec_id)
    cache_dir = CACHE_DIR / spec_clean / args.doc_version
    cache_dir.mkdir(parents=True, exist_ok=True)
    
    zip_path = cache_dir / "target.zip"
    
    # Minimal caching logic: if ZIP exists, we assume it's valid
    if not zip_path.exists():
        download_with_retry(url, zip_path)
    else:
        logging.info(f"Using cached ZIP: {zip_path}")
        
    # Find already extracted file
    extracted_path = None
    for ext in ['.docx', '.doc', '.pdf', '.DOCX', '.DOC', '.PDF']:
        matches = list(cache_dir.glob(f"*{ext}"))
        if matches:
            extracted_path = matches[0]
            break
            
    if not extracted_path:
        logging.info("Extracting document...")
        extracted_path = extract_archive(zip_path, cache_dir)
        
    if args.json:
        print(json.dumps({
            "spec_id": args.spec_id,
            "doc_version": args.doc_version,
            "source_url": url,
            "zip_path": str(zip_path),
            "extracted_document": str(extracted_path)
        }, indent=2))
    else:
        print(f"Extracted document: {extracted_path}")

if __name__ == "__main__":
    main()
