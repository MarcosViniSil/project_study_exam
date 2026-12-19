from datetime import datetime, timezone, timedelta
import logging
from typing import NoReturn
from shared.models.enum.execution_status import ExecutionStatus
from src.exception.application import DomainException
from shared.db.database import Database
from shared.models.enum.execution_type import ExecutionType

BRAZIL_TZ = timezone(timedelta(hours=-3))

logger = logging.getLogger(__name__)


class ExecutionRegistration:
    def __init__(self, db: Database):
        self.db = db
        self.started_at = datetime.now(BRAZIL_TZ).strftime("%Y-%m-%d %H:%M:%S")

    def save_successfully_execution(self, tracking_id: int, started_at: str, execution_type: ExecutionType) -> None:
        current_date = datetime.now(BRAZIL_TZ).strftime("%Y-%m-%d %H:%M:%S")
        ctx = {"tracking_id": tracking_id}
        try:
            execution_id = self.db.insert(
                "INSERT INTO execution(execution_type,started_at,end_at,status, error_description) VALUES(%s,%s,%s,%s,%s)",
                (
                    execution_type.value,
                    started_at,
                    current_date,
                    ExecutionStatus.PASS.value,
                    None,
                ),
            )
            self.db.insert(
                "INSERT INTO tracking_execution(tracking_id,execution_id) VALUES (%s,%s)",
                (tracking_id, execution_id),
                returning=None,
            )
            logger.debug(
                "Success registration in database",
                extra={**ctx, "execution_id": execution_id},
            )
        except Exception as e:
            logger.exception(
                "Failed to register successfully execution database", extra=ctx
            )
            raise DomainException(
                f"There was an error when trying to register successfully execution database. Tracking_id: {tracking_id}"
            ) from e

    def create_tracking(self, video_id: str, execution_type: ExecutionType) -> int:
        video_study_id = self._get_video_study_id(video_id,execution_type)
        current_date = datetime.now(BRAZIL_TZ).strftime("%Y-%m-%d %H:%M:%S")
        try:
            result = self.db.insert(
                "INSERT INTO tracking(video_study_id,started_at) VALUES(%s,%s)",
                (video_study_id, current_date),
            )
            logger.debug(
                "Inserted tracking row",
                extra={"video_id": video_id, "video_study_id": video_study_id, "tracking_id": result},
            )
            return result
        except Exception as e:
            ctx = {"tracking_id": self.tracking_id}
            logger.exception("Failed to _get_video_study_id", extra=ctx)
            self._fail(f"It was not possible to get create_tracking because the following exception occurred: {str(e)}",execution_type,extra={"video_id": video_id},)

    def _get_video_study_id(self, video_id: str, execution_type: ExecutionType) -> int:
        try:
            result = self.db.fetch_one("SELECT id FROM video_study WHERE video_id = %s", (video_id,))

            if not result:
                logger.error("video_study lookup returned no result", extra={"video_id": video_id})
                self._fail(
                    "It was not possible to get video_study_id because the value of result is none",
                    extra={"video_id": video_id},
                )

            if result['id'] is None:
                logger.error("video_study.id is NULL", extra={"video_id": video_id})
                self._fail(
                    "It was not possible to get video_study_id because result['id'] is none",
                    execution_type,
                    extra={"video_id": video_id},
                )

            return result['id']
        except Exception as e:
            ctx = {"tracking_id": self.tracking_id}
            logger.exception("Failed to _get_video_study_id", extra=ctx)
            self._fail(f"It was not possible to get _get_video_study_id because the following exception occurred: {str(e)}",extra={"video_id": video_id},)
    
    def _fail(self, msg: str, execution_type: ExecutionType,extra: dict | None = None) -> NoReturn:
        logger.error(
            "There was an error when trying to execute some common operation related to execution and tracking",
            extra={"tracking_id": self.tracking_id, **(extra or {})},
        )
        self._register_error(msg, self.tracking_id,self.started_at,execution_type, extra=extra)
        raise DomainException(
            f"There was an error when trying to execute some common operation related to execution and tracking. Tracking_id: {self.tracking_id}"
        )

    def _register_error(
        self, error_description: str, tracking_id: int,started_at: str,execution_type:ExecutionType, extra: dict | None = None) -> None:
        if not error_description:
            raise DomainException("error_description is required to register an error")

        current_date = datetime.now(BRAZIL_TZ).strftime("%Y-%m-%d %H:%M:%S")
        ctx = {"tracking_id": tracking_id, **(extra or {})}

        try:
            execution_id = self.db.insert(
                "INSERT INTO execution(execution_type,started_at,end_at,status, error_description) VALUES(%s,%s,%s,%s,%s)",
                (
                    execution_type.value,
                    started_at,
                    current_date,
                    ExecutionStatus.FAIL.value,
                    error_description,
                ),
            )
            self.db.insert(
                "INSERT INTO tracking_execution(tracking_id,execution_id) VALUES (%s,%s)",
                (tracking_id, execution_id),
                returning=None,
            )
            logger.debug(
                "Error registered in database",
                extra={
                    **ctx,
                    "execution_id": execution_id,
                    "error_description": error_description,
                },
            )
        except Exception as e:
            logger.exception("Failed to register error on database", extra=ctx)
            raise DomainException(
                f"There was an error when trying to register error on database. Tracking_id: {tracking_id}"
            ) from e
