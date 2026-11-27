import argparse
import getpass
import re
import sys
from hmac import compare_digest

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth.security import hash_password
from app.auth.service import set_admin_password
from app.database.session import SessionLocal
from app.models.auth import AuthUser

USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{2,63}$")
MIN_PASSWORD_LENGTH = 12


def _read_password() -> str | None:
    password = getpass.getpass("Administrator password (12+ characters): ")
    confirmation = getpass.getpass("Confirm administrator password: ")
    if not compare_digest(password, confirmation):
        print("Passwords did not match.", file=sys.stderr)
        return None
    if len(password) < MIN_PASSWORD_LENGTH or len(password) > 1024:
        print("Password must contain 12 to 1024 characters.", file=sys.stderr)
        return None
    return password


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Securely initialize or reset the single administrator account."
    )
    parser.add_argument(
        "--reset-password",
        action="store_true",
        help="Set a new password and revoke existing sessions.",
    )
    args = parser.parse_args()

    try:
        with SessionLocal() as database:
            user = database.scalar(select(AuthUser).where(AuthUser.id == 1))
            if user is not None and not args.reset_password:
                print(
                    "Administrator already initialized. Use --reset-password to rotate it.",
                    file=sys.stderr,
                )
                return 1
            if user is None and args.reset_password:
                print("No administrator account exists to reset.", file=sys.stderr)
                return 1

            if user is None:
                username = input("Administrator username: ").strip().lower()
                if not USERNAME_PATTERN.fullmatch(username):
                    print(
                        "Username must be 3-64 letters, numbers, dots, underscores, or hyphens.",
                        file=sys.stderr,
                    )
                    return 1
            else:
                username = user.username

            password = _read_password()
            if password is None:
                return 1

            if user is None:
                database.add(
                    AuthUser(
                        id=1,
                        username=username,
                        password_hash=hash_password(password),
                    )
                )
                database.commit()
                print("Administrator account initialized.")
            else:
                set_admin_password(database, user, password)
                print("Administrator password updated; existing sessions revoked.")
    except SQLAlchemyError:
        print("Administrator account operation failed.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
