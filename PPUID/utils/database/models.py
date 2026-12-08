"""PPUID 自己的数据表：米游社账号与星布谷地绑定

不复用核心的 GsUser / GsBind，避免与其它插件的账号数据混在同一张表里。
"""

from typing import Any, Dict, Optional

from sqlmodel import Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from gsuid_core.server import on_core_start
from gsuid_core.utils.database.base_models import (
    BaseModel,
    with_session,
    with_read_session,
)


class PPUIDAccount(BaseModel, table=True):
    """米游社账号：一个用户可绑定多个账号，但只有一个处于启用状态"""

    __table_args__: Dict[str, Any] = {"extend_existing": True}

    mys_id: str = Field(title="米游社通行证ID")
    cookie: str = Field(title="Cookie")
    stoken: Optional[str] = Field(default=None, title="Stoken")
    pp_uid: str = Field(default="", title="星布谷地UID")
    nickname: Optional[str] = Field(default=None, title="游戏昵称")
    active: str = Field(default="on", title="是否启用")

    @classmethod
    @with_read_session
    async def get_active(
        cls,
        session: AsyncSession,
        user_id: str,
        bot_id: str,
    ) -> Optional["PPUIDAccount"]:
        """取当前启用中的账号"""
        stmt = (
            select(cls)
            .where(cls.user_id == user_id)
            .where(cls.bot_id == bot_id)
            .where(cls.active == "on")
        )
        result = await session.execute(stmt)
        return result.scalars().first()

    @classmethod
    @with_read_session
    async def get_by_user(
        cls,
        session: AsyncSession,
        user_id: str,
        bot_id: str,
    ) -> Optional["PPUIDAccount"]:
        """取该用户的任意一条记录，用于判重"""
        stmt = (
            select(cls)
            .where(cls.user_id == user_id)
            .where(cls.bot_id == bot_id)
        )
        result = await session.execute(stmt)
        return result.scalars().first()

    @classmethod
    @with_session
    async def save_account(
        cls,
        session: AsyncSession,
        user_id: str,
        bot_id: str,
        mys_id: str,
        cookie: str,
        stoken: Optional[str],
        pp_uid: str,
        nickname: Optional[str] = None,
    ) -> "PPUIDAccount":
        """写入或更新账号，并把同用户其它记录置为停用"""
        stmt = (
            select(cls)
            .where(cls.user_id == user_id)
            .where(cls.bot_id == bot_id)
        )
        result = await session.execute(stmt)
        existing = result.scalars().all()

        for item in existing:
            item.active = "on" if item.mys_id == mys_id else "off"
            session.add(item)

        target = next((x for x in existing if x.mys_id == mys_id), None)
        if target is None:
            target = cls(
                user_id=user_id,
                bot_id=bot_id,
                mys_id=mys_id,
                cookie=cookie,
                stoken=stoken,
                pp_uid=pp_uid,
                nickname=nickname,
                active="on",
            )
        else:
            target.cookie = cookie
            target.stoken = stoken
            target.pp_uid = pp_uid
            target.nickname = nickname
            target.active = "on"
        session.add(target)
        return target

    @classmethod
    @with_session
    async def remove_account(
        cls,
        session: AsyncSession,
        user_id: str,
        bot_id: str,
    ) -> int:
        """删除该用户所有记录，返回删除条数"""
        stmt = (
            select(cls)
            .where(cls.user_id == user_id)
            .where(cls.bot_id == bot_id)
        )
        result = await session.execute(stmt)
        rows = result.scalars().all()
        for row in rows:
            await session.delete(row)
        return len(rows)


@on_core_start
async def _ensure_ppuid_tables() -> None:
    """插件表不在核心 CORE_DATABASE_MODEL_MODULES 里，需自己 create_all"""
    from sqlmodel import SQLModel

    from gsuid_core.logger import logger
    from gsuid_core.utils.database.base_models import engine

    tables = [PPUIDAccount.__table__]  # type: ignore[attr-defined]
    async with engine.begin() as conn:
        await conn.run_sync(lambda c: SQLModel.metadata.create_all(c, tables=tables))
    logger.debug("[PPUID] 数据表已就绪")
