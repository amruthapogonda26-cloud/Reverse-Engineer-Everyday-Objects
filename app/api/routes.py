"""HTTP API routes for object detection and model inspection."""

from fastapi import APIRouter, File, HTTPException, Query, UploadFile, status

from app.config import settings
from app.models.schemas import (
    AIStatusResponse,
    AnalysisContextResponse,
    AskAIRequest,
    AskAIResponse,
    ClearChatResponse,
    CompareComponentsRequest,
    ComponentComparisonResponse,
    DetectionResponse,
    HealthResponse,
    ModelInspectionResult,
    ObjectAnalysisSummary,
    SupportedFormatsResponse,
)
from app.services.detector import (
    SUPPORTED_IMAGE_FORMATS,
    SUPPORTED_MODEL_FORMATS,
    BaseDetector,
    HeuristicRegionDetector,
    InvalidImageError,
    decode_image,
    inspect_model_bytes,
)
from app.services.interactive_ai import (
    AIProviderError,
    ComponentNotFoundError,
    ContextNotFoundError,
    InteractiveAIService,
    create_default_interactive_ai_service,
)

router = APIRouter()
_detector: BaseDetector = HeuristicRegionDetector()
_interactive_ai: InteractiveAIService = create_default_interactive_ai_service()


def get_detector() -> BaseDetector:
    """Return the active object detector backend."""
    return _detector


def get_interactive_ai_service() -> InteractiveAIService:
    """Return the active interactive AI and context service."""
    return _interactive_ai


async def _read_bounded_upload(upload: UploadFile) -> tuple[str, bytes]:
    """Read an uploaded file while enforcing non-empty and max-size constraints."""
    data = await upload.read()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Uploaded file exceeds max size of {settings.max_upload_bytes} bytes.",
        )
    return upload.filename or "unnamed", data


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health_check() -> HealthResponse:
    """Return service health and active detector/AI backend metadata."""
    ai_service = get_interactive_ai_service()
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=settings.app_version,
        detector_backend=get_detector().name,
        live_ai_connected=ai_service.is_live_ai_connected,
        ai_provider=ai_service.provider_name,
    )


@router.get(
    f"{settings.api_prefix}/ai/status",
    response_model=AIStatusResponse,
    tags=["interactive-ai"],
)
def ai_status() -> AIStatusResponse:
    """Return whether live Gemini AI is connected for the frontend status badge."""
    return get_interactive_ai_service().get_status()


@router.get(
    f"{settings.api_prefix}/supported-formats",
    response_model=SupportedFormatsResponse,
    tags=["metadata"],
)
def supported_formats() -> SupportedFormatsResponse:
    """List supported image and model artifact formats."""
    return SupportedFormatsResponse(
        image_formats=SUPPORTED_IMAGE_FORMATS,
        model_formats=SUPPORTED_MODEL_FORMATS,
    )


@router.post(
    f"{settings.api_prefix}/detect",
    response_model=DetectionResponse,
    tags=["detection"],
)
async def detect_objects(
    file: UploadFile = File(..., description="Image file to analyze"),
    confidence_threshold: float = Query(
        default=settings.default_confidence_threshold,
        ge=0.0,
        le=1.0,
        description="Minimum confidence threshold between 0.0 and 1.0",
    ),
) -> DetectionResponse:
    """Detect foreground object bounding boxes in an uploaded image."""
    filename, data = await _read_bounded_upload(file)
    try:
        image = decode_image(data)
    except InvalidImageError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return get_detector().detect(
        image=image,
        filename=filename,
        confidence_threshold=confidence_threshold,
    )


@router.post(
    f"{settings.api_prefix}/inspect-model",
    response_model=ModelInspectionResult,
    tags=["inspection"],
)
async def inspect_model(
    file: UploadFile = File(..., description="Model artifact or config file to inspect"),
) -> ModelInspectionResult:
    """Safely inspect an uploaded model artifact's format and static metadata."""
    filename, data = await _read_bounded_upload(file)
    return inspect_model_bytes(filename=filename, data=data)


@router.post(
    f"{settings.api_prefix}/ai/analyze-context",
    response_model=AnalysisContextResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["interactive-ai"],
)
async def analyze_and_create_context(
    file: UploadFile = File(..., description="Image file of an everyday object to analyze"),
    object_hint: str | None = Query(
        default=None,
        max_length=120,
        description="Optional hint naming the object in the image",
    ),
) -> AnalysisContextResponse:
    """Analyze an object image and initialize a stateful AI conversation session."""
    filename, data = await _read_bounded_upload(file)
    try:
        image = decode_image(data)
    except InvalidImageError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    mime_type = file.content_type or f"image/{(image.format or 'png').lower()}"
    try:
        return get_interactive_ai_service().analyze_and_create_context(
            image_bytes=data,
            mime_type=mime_type,
            filename=filename,
            object_hint=object_hint,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post(
    f"{settings.api_prefix}/ai/context",
    response_model=AnalysisContextResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["interactive-ai"],
)
def create_analysis_context(analysis: ObjectAnalysisSummary) -> AnalysisContextResponse:
    """Seed an interactive session from an existing object analysis summary."""
    return get_interactive_ai_service().create_context(analysis)


@router.get(
    f"{settings.api_prefix}/ai/contexts",
    response_model=list[AnalysisContextResponse],
    tags=["interactive-ai"],
)
def list_analysis_contexts() -> list[AnalysisContextResponse]:
    """List all stored object analysis sessions."""
    return get_interactive_ai_service().list_contexts()


@router.get(
    f"{settings.api_prefix}/ai/context/{{session_id}}",
    response_model=AnalysisContextResponse,
    tags=["interactive-ai"],
)
def get_analysis_context(session_id: str) -> AnalysisContextResponse:
    """Retrieve the stored analysis context and conversation turns for a session."""
    try:
        return get_interactive_ai_service().get_context(session_id)
    except ContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    f"{settings.api_prefix}/ai/context/{{session_id}}/clear-chat",
    response_model=ClearChatResponse,
    tags=["interactive-ai"],
)
@router.delete(
    f"{settings.api_prefix}/ai/context/{{session_id}}/chat",
    response_model=ClearChatResponse,
    tags=["interactive-ai"],
)
def clear_analysis_chat(session_id: str) -> ClearChatResponse:
    """Clear Q&A and comparison history for the Clear Chat button."""
    try:
        return get_interactive_ai_service().clear_chat(session_id)
    except ContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    f"{settings.api_prefix}/ai/ask",
    response_model=AskAIResponse,
    tags=["interactive-ai"],
)
def ask_ai(payload: AskAIRequest) -> AskAIResponse:
    """Ask an object-related question while maintaining analysis context."""
    try:
        return get_interactive_ai_service().ask(
            question=payload.question,
            session_id=payload.session_id,
            object_context=payload.object_context,
            selected_component_id=payload.selected_component_id,
            chat_history=payload.chat_history,
        )
    except ContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except AIProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post(
    f"{settings.api_prefix}/ai/compare",
    response_model=ComponentComparisonResponse,
    tags=["interactive-ai"],
)
def compare_components(payload: CompareComponentsRequest) -> ComponentComparisonResponse:
    """Compare two components of an analyzed object and return structured results."""
    try:
        return get_interactive_ai_service().compare_components(
            component_a=payload.component_a,
            component_b=payload.component_b,
            session_id=payload.session_id,
            object_context=payload.object_context,
            criteria=payload.criteria,
        )
    except ContextNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (ComponentNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except AIProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
