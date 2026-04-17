from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import os, uuid, shutil

from backend.app.services.workflow import AnalysisWorkflow
from backend.app.core.auth import verify_token  # adjust import if needed

router = APIRouter()
security = HTTPBearer(auto_error=False)

# In-memory store for session results (replace with DB in production)
analysis_sessions: dict = {}

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Validate Bearer token and return user. Skips auth if no token (dev mode)."""
    if credentials is None:
        return {"user_id": "anonymous"}
    try:
        return verify_token(credentials.credentials)
    except Exception:
        # In dev mode, allow unauthenticated requests
        return {"user_id": "anonymous"}


async def run_workflow_background(session_id: str, video_path: str):
    """Background task to run the analysis workflow."""
    try:
        analysis_sessions[session_id]["status"] = "processing"
        workflow = AnalysisWorkflow()
        state = await workflow.run_analysis(session_id, video_path)
        analysis_sessions[session_id]["status"] = "completed"
        analysis_sessions[session_id]["results"] = state.final_report
    except Exception as e:
        analysis_sessions[session_id]["status"] = "error"
        analysis_sessions[session_id]["error"] = str(e)
        print(f"❌ Background analysis failed: {e}")
    finally:
        # Clean up uploaded video file
        if os.path.exists(video_path):
            os.remove(video_path)


@router.post("/analyze")
async def analyze_speech(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """
    Upload a video and start speech analysis.
    Returns a session_id to poll for results.
    """
    # Validate file type
    allowed_types = ["video/mp4", "video/quicktime", "video/x-msvideo", "video/webm", "video/avi"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.content_type}. Use MP4, MOV, AVI, or WebM.")

    # Validate file size (50MB)
    MAX_SIZE = 50 * 1024 * 1024
    contents = await file.read()
    if len(contents) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="File exceeds 50MB limit.")

    # Save file to disk
    session_id = str(uuid.uuid4())
    ext = os.path.splitext(file.filename)[1] or ".mp4"
    video_filename = f"{session_id}{ext}"
    video_path = os.path.join(UPLOAD_DIR, video_filename)

    with open(video_path, "wb") as f:
        f.write(contents)

    # Register session
    analysis_sessions[session_id] = {
        "status": "queued",
        "results": None,
        "error": None
    }

    # Run analysis in background
    background_tasks.add_task(run_workflow_background, session_id, video_path)

    return {
        "session_id": session_id,
        "status": "queued",
        "message": "Analysis started. Poll /api/analysis/results/{session_id} for updates."
    }


@router.get("/results/{session_id}")
async def get_results(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Poll for analysis results by session_id.
    Returns status: 'queued' | 'processing' | 'completed' | 'error'
    """
    session = analysis_sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    return {
        "session_id": session_id,
        "status": session["status"],
        "results": session.get("results"),
        "error": session.get("error")
    }


@router.get("/sessions")
async def list_sessions(current_user: dict = Depends(get_current_user)):
    """List all analysis sessions (dev/debug endpoint)."""
    return [
        {"session_id": sid, "status": data["status"]}
        for sid, data in analysis_sessions.items()
    ]