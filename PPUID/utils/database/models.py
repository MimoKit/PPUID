"""PPUID 自己的数据表：米游社账号与星布谷地绑定

不复用核心的 GsUser / GsBind，避免与其它插件的账号数据混在同一张表里。
"""

from typing import Any, Optional

from sqlmodel import Field, col
from sqlalchemy import Table, select
from sqlalchemy.ext.asyncio import AsyncSession

from gsuid_core.server import on_core_start
from gsuid_core.utils.database.startup import exec_list
from gsuid_core.utils.database.base_models import (
    BaseModel,
    with_session,
    with_read_session,
)


class PPUIDAccount(BaseModel, table=True):
    """米游社账号：一个用户可绑定多个账号，但只有一个处于启用状态"""

    __table_args__: dict[str, Any] = {"extend_existing": True}

    mys_id: str = Field(title="米游社通行证ID")
    cookie: str = Field(title="Cookie")
    stoken: str | None = Field(default=None, title="Stoken")
    pp_uid: str = Field(default="", title="星布谷地UID")
    nickname: str | None = Field(default=None, title="游戏昵称")
    active: str = Field(default="on", title="是否启用")
    auto_sign: str = Field(default="off", title="自动签到开关")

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
            .where(col(cls.user_id) == user_id)
            .where(col(cls.bot_id) == bot_id)
            .where(col(cls.active) == "on")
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
        stmt = select(cls).where(col(cls.user_id) == user_id).where(col(cls.bot_id) == bot_id)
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
        stoken: str | None,
        pp_uid: str,
        nickname: str | None = None,
    ) -> "PPUIDAccount":
        """写入或更新账号，并把同用户其它记录置为停用"""
        stmt = select(cls).where(col(cls.user_id) == user_id).where(col(cls.bot_id) == bot_id)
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
    async def set_auto_sign(
        cls,
        session: AsyncSession,
        user_id: str,
        bot_id: str,
        enable: bool,
    ) -> int:
        """开关该用户的自动签到，返回受影响条数"""
        stmt = select(cls).where(col(cls.user_id) == user_id).where(col(cls.bot_id) == bot_id)
        result = await session.execute(stmt)
        rows = result.scalars().all()
        for row in rows:
            row.auto_sign = "on" if enable else "off"
            session.add(row)
        return len(rows)

    @classmethod
    @with_read_session
    async def get_auto_sign_users(
        cls,
        session: AsyncSession,
    ) -> list["PPUIDAccount"]:
        """取所有开启了自动签到的账号"""
        stmt = select(cls).where(col(cls.auto_sign) == "on").where(col(cls.active) == "on")
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @classmethod
    @with_session
    async def remove_account(
        cls,
        session: AsyncSession,
        user_id: str,
        bot_id: str,
    ) -> int:
        """删除该用户所有记录，返回删除条数"""
        stmt = select(cls).where(col(cls.user_id) == user_id).where(col(cls.bot_id) == bot_id)
        result = await session.execute(stmt)
        rows = result.scalars().all()
        for row in rows:
            await session.delete(row)
        return len(rows)


def _ppuid_table() -> Table:
    """取模型对应的 Table 对象

    SQLModel 的 __table__ 不在类型标注里，用 isinstance 收窄拿到真实类型。
    """
    table = PPUIDAccount.__table__
    if not isinstance(table, Table):
        raise RuntimeError("PPUIDAccount.__table__ 不可用，插件加载顺序异常")
    return table


@on_core_start
async def _ensure_ppuid_tables() -> None:
    """插件表不在核心 CORE_DATABASE_MODEL_MODULES 里，需自己 create_all"""
    from sqlmodel import SQLModel

    from gsuid_core.logger import logger
    from gsuid_core.utils.database.base_models import engine

    async with engine.begin() as conn:
        await conn.run_sync(lambda c: SQLModel.metadata.create_all(c, tables=[_ppuid_table()]))
    logger.debug("[PPUID] 数据表已就绪")


# create_all 不给已存在的表补列，旧库靠核心的 exec_list 机制在启动前补
exec_list.extend(
    [
        'ALTER TABLE PPUIDAccount ADD COLUMN auto_sign TEXT DEFAULT "off"',
    ]
)
