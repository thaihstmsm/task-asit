from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, Integer, Time


class Base(DeclarativeBase):
    pass


class LeaveType(Base):
    __tablename__ = "leave_types"

    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plate: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)


class WorkSchedule(Base):
    __tablename__ = "work_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    start_time: Mapped[str] = mapped_column(String(5), nullable=False, default="09:00")  # HH:MM format
    end_time: Mapped[str] = mapped_column(String(5), nullable=False, default="17:00")    # HH:MM format
    description: Mapped[str] = mapped_column(String(200), nullable=True)


def seed_reference_data(session) -> None:
    # Seed leave types if empty
    if session.query(LeaveType).count() == 0:
        session.add_all(
            [
                LeaveType(code="ANNUAL", name="Nghỉ phép năm"),
                LeaveType(code="SICK", name="Nghỉ ốm"),
                LeaveType(code="UNPAID", name="Nghỉ không lương"),
            ]
        )
    # Seed vehicles if empty
    if session.query(Vehicle).count() == 0:
        session.add_all(
            [
                Vehicle(plate="30A-12345"),
                Vehicle(plate="30B-67890"),
            ]
        )
    # Seed work schedule if empty
    if session.query(WorkSchedule).count() == 0:
        session.add_all(
            [
                WorkSchedule(start_time="09:00", end_time="17:00", description="Giờ làm việc chuẩn"),
            ]
        )
    session.commit()


