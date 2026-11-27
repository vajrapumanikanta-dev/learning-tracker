from typing import TypeVar

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select

from app.core.exceptions import ResourceConflict

ModelT = TypeVar("ModelT")


def get_page(
    session: Session,
    statement: Select[tuple[ModelT]],
    page: int,
    page_size: int,
) -> tuple[list[ModelT], int]:
    count_statement = select(func.count()).select_from(
        statement.order_by(None).subquery()
    )
    total = int(session.scalar(count_statement) or 0)
    items = session.scalars(
        statement.offset((page - 1) * page_size).limit(page_size)
    ).all()
    return list(items), total


def commit_changes(session: Session) -> None:
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ResourceConflict() from exc


def save(session: Session, resource: ModelT) -> ModelT:
    session.add(resource)
    commit_changes(session)
    session.refresh(resource)
    return resource


def delete(session: Session, resource: ModelT) -> None:
    session.delete(resource)
    commit_changes(session)
