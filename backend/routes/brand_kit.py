"""Brand Kit API endpoints."""
from fastapi import APIRouter, Request, HTTPException

from services.brand_kit import save_brand_kit, get_brand_kit, list_brand_kits

router = APIRouter(prefix="/brand-kit")


@router.post("/save")
async def api_save_brand_kit(request: Request):
    """Save the user's brand kit configuration."""
    body = await request.json()
    user_id = body.get("user_id", "default")
    kit = {
        "primary_color": body.get("primary_color", "#1a73e8"),
        "secondary_color": body.get("secondary_color", "#f5f5f5"),
        "font_name": body.get("font_name", "Arial"),
        "logo_url": body.get("logo_url"),
        "apply_to_all": body.get("apply_to_all", False),
    }
    result = save_brand_kit(user_id, kit)
    return {"success": True, "brand_kit": result}


@router.get("/get")
async def api_get_brand_kit(user_id: str = "default"):
    """Get the user's brand kit configuration."""
    kit = get_brand_kit(user_id)
    return kit


@router.get("/list")
async def api_list_brand_kits():
    """List all brand kits."""
    return list_brand_kits()
