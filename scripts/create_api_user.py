#!/usr/bin/env python3
"""
ZenithX ERP — API User Creation Bootstrap Script

Explicitly creates an API user and authorizes them for a specific company.
Usage:
    python scripts/create_api_user.py <username> <password> <company_id>
"""

import sys
import argparse
import logging
from sqlalchemy.orm import Session

# Add the project root to sys.path if needed, assuming run from root
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from app.config.app_config import AppConfig
from app.application import ZenithXApplication
from app.database.session import DatabaseSession
from app.models.api_user import ApiUser, ApiUserCompanyAccess
from app.models.company import Company
from app.utils.crypto import hash_password

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("create_api_user")

def main():
    parser = argparse.ArgumentParser(description="Create an API User for ZenithX ERP Web API")
    parser.add_argument("username", help="The username for the new API user")
    parser.add_argument("password", help="The password for the new API user")
    parser.add_argument("company_id", help="The ID of the company to grant access to")
    args = parser.parse_args()

    # Initialize just the DB
    AppConfig.initialize()
    zenith_app = ZenithXApplication()
    zenith_app._initialize_database()
    zenith_app._wire_di_container()

    session_manager = zenith_app._container.resolve(DatabaseSession)

    with session_manager.session() as session:
        # Check if company exists
        company = session.query(Company).filter_by(id=args.company_id, is_active=True).first()
        if not company:
            logger.error(f"Company with ID '{args.company_id}' not found or inactive.")
            sys.exit(1)

        # Check if user already exists
        api_user = session.query(ApiUser).filter_by(username=args.username).first()
        if not api_user:
            logger.info(f"Creating new API user '{args.username}'...")
            api_user = ApiUser(
                username=args.username,
                password_hash=hash_password(args.password),
                is_active=True
            )
            session.add(api_user)
            session.commit()
            session.refresh(api_user)
        else:
            logger.info(f"API user '{args.username}' already exists. Updating password...")
            api_user.password_hash = hash_password(args.password)
            session.commit()

        # Check company access
        access = session.query(ApiUserCompanyAccess).filter_by(
            api_user_id=api_user.id,
            company_id=company.id
        ).first()

        if not access:
            logger.info(f"Granting access to company '{company.name}'...")
            access = ApiUserCompanyAccess(
                api_user_id=api_user.id,
                company_id=company.id
            )
            session.add(access)
            session.commit()
        else:
            logger.info(f"User already has access to company '{company.name}'.")

    logger.info("Successfully created/updated API user.")

if __name__ == "__main__":
    main()
