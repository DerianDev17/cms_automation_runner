"""Router principal de la API CMS Automation."""

from fastapi import APIRouter

from .modules import router as modules_router
from .flows import router as flows_router
from .executions import router as executions_router
from .evidence import router as evidence_router
from .data import router as data_router
from .excel_upload import router as excel_router
from .testdata_upload import router as testdata_router
from .validations import router as validations_router
from .steps import router as steps_router
from .assistant import router as assistant_router

api_router = APIRouter(prefix="/api")
api_router.include_router(modules_router, tags=["modules"])
api_router.include_router(flows_router, tags=["flows"])
api_router.include_router(executions_router, tags=["executions"])
api_router.include_router(evidence_router, tags=["evidence"])
api_router.include_router(data_router, tags=["data"])
api_router.include_router(excel_router, tags=["excel"])
api_router.include_router(testdata_router, tags=["testdata"])
api_router.include_router(validations_router, tags=["validations"])
api_router.include_router(steps_router, tags=["steps"])
api_router.include_router(assistant_router, tags=["assistant"])
