import logging
import json
import traceback
import requests
import asyncio

from logging.handlers import RotatingFileHandler
from fastapi import FastAPI, HTTPException, Request, Body, Query, Security, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from supabase_client import supabase
from pydantic import BaseModel
from datetime import datetime, timedelta, timezone
import bcrypt
import secrets

import functions.helpers as helpers
import functions.calculations as calculations
import queries as gql

CHILD_TABLES = [
    "user_genres_affinity",
    "user_tags_affinity",
    "user_studios_affinity",
    "user_directors_affinity",
    "users_anime",
]
UPDATE_FIELDS = {
    "anilist_id",
    "title",
    "format",
    "episodes",
    "status",
    "start_date",
    "end_date",
    "mean_score",
    "popularity",
    "source",
    "cover",
}

# Logging setup.
logger = logging.getLogger("app_logger")
logger.setLevel(logging.ERROR)
file_handler = RotatingFileHandler("error.log", maxBytes=5_000_000, backupCount=1)
formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

# FastAPI setup.
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

class LoginRequest(BaseModel):
    username: str
    password: str

class UnlockAdminRequest(BaseModel):
    account_id: int

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Intercepts uncaught exceptions and logs the stack trace to a secure internal file.
    
    args:
        request (Request): the FastAPI request object.
        exc (Exception): the uncaught exception.
    
    returns:
        JSONResponse: contains a generic error message.
    """
    tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    logger.error(f"Unhandled Exception at {request.method} {request.url.path}:\n{tb}")
    
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."}
    )

def verify_active_session(credentials: HTTPAuthorizationCredentials = Security(security)):
    token = credentials.credentials
    
    res = supabase.table("accounts").select("account_id, role_id, username").eq("session_token", token).execute()
    
    if not res.data or len(res.data) == 0:
        raise HTTPException(status_code=401, detail="Invalid or expired session. Please log in again.")
        
    return res.data[0]

@app.get("/api/test-error")
def test_error():
    """
    Testing route to verify that the internal logging is functional.
    """
    raise RuntimeError("Test error to verify logging functionalities.")

@app.post("/api/login")
async def login(credentials: LoginRequest):
    try:
        account_query = (
            supabase.table("accounts")
            .select("*", count="exact")
            .eq("username", credentials.username)
            .execute()
        )

        if not account_query.data or len(account_query.data) == 0:
            raise HTTPException(status_code=401, detail="Invalid credentials. Please try again.")

        user = account_query.data[0]
        account_id = user["account_id"]
        role_id = user["role_id"]
        stored_hash = user["password"]

        input_password_bytes = credentials.password.encode("utf-8")
        stored_hash_bytes = stored_hash.encode("utf-8") if isinstance(stored_hash, str) else stored_hash

        locked_until = user["locked_until"]
        if locked_until:
            lock_time = datetime.fromisoformat(locked_until.replace("Z", "+00:00"))
            if datetime.now(timezone.utc) < lock_time:
                raise HTTPException(status_code=403, detail="Account is locked due to too many failed login attempts. Please contact the director.")

        if not bcrypt.checkpw(input_password_bytes, stored_hash_bytes):
            current_failures = user["failed_attempts"] + 1
            update_data = {"failed_attempts": current_failures}

            is_director = (role_id == 1)
            if current_failures >= 5 and not is_director:
                update_data["locked_until"] = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat()

            supabase.table("accounts").update(update_data).eq("account_id", account_id).execute()
            attempts_left = max(0, 5 - current_failures)
            if is_director:
                raise HTTPException(status_code=401, detail="Invalid credentials.")
            else:
                attempts_left = max(0, 5 - current_failures)
                if attempts_left == 0:
                    raise HTTPException(
                        status_code=403, 
                        detail="Account is locked due to too many failed login attempts. Please contact the director."
                    )
                else:
                    raise HTTPException(
                        status_code=401, 
                        detail=f"Invalid credentials. {attempts_left} attempts remaining before lockout."
                    )

        new_session_token = secrets.token_urlsafe(32)
        supabase.table("accounts").update({
            "failed_attempts": 0,
            "locked_until": None,
            "session_token": new_session_token
        }).eq("account_id", account_id).execute()

        if not user.get("password_set", False):
            return {
                "require_password_change": True,
                "access_token": new_session_token,
                "token_type": "bearer",
                "role": role_id,
            }

        return {"access_token": new_session_token, "token_type": "bearer", "role": role_id}

    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Login failed for '{credentials.username}': {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred during login.")

@app.post("/api/unlock-admin")
def unlock_admin(payload: UnlockAdminRequest, current_user: dict = Depends(verify_active_session)):
    try:
        if current_user.get("role_id") not in [1, 2]:
            raise HTTPException(
                status_code=403,
                detail="Access denied. Administrator privileges required."
            )

        supabase_query = (
            supabase.table("accounts")
            .update({"failed_attempts": 0, "locked_until": None})
            .eq("account_id", payload.account_id)
            .neq("role_id", 1)
            .execute()
        )

        if not supabase_query.data:
            raise HTTPException(status_code=404, detail="Admin account not found.")

        return {"message": "Admin account unlocked successfully."}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unlocking admin failed: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred while unlocking the admin.")

@app.post("/api/create-admin")
async def create_admin(credentials: LoginRequest, current_user: dict = Depends(verify_active_session) ):
    try:
        if current_user.get("role_id") != 1:
            raise HTTPException(status_code=403, detail="Access denied.")

        existing = (
            supabase.table("accounts")
            .select("username")
            .eq("username", credentials.username)
            .execute()
        )
        if existing.data:
            raise HTTPException(status_code=400, detail="Username already exists.")

        hashed_password = bcrypt.hashpw(credentials.password.encode('utf-8'), bcrypt.gensalt()).decode("utf-8")
        supabase.table("accounts").insert({
            "username": credentials.username,
            "password": hashed_password,
            "password_set": False,
            "role_id": 2
        }).execute()
        
        return {"message": f"Admin account '{credentials.username}' created successfully by Director {current_user.get('username')}."}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/update-password")
async def update_password(credentials: LoginRequest, current_user: dict = Depends(verify_active_session)):
    try:
        if current_user.get("role_id") not in [1, 2]:
            raise HTTPException(
                status_code=403,
                detail="Access denied. Administrator privileges required."
            )

        existing = (
            supabase.table("accounts")
            .select("account_id, username")
            .eq("username", credentials.username)
            .execute()
        )
        if not existing.data:
            raise HTTPException(status_code=404, detail="Username does not exist.")

        hashed_password = bcrypt.hashpw(
            credentials.password.encode('utf-8'),
            bcrypt.gensalt()
        ).decode("utf-8")

        supabase.table("accounts").update(
            {"password": hashed_password, "password_set": True}
        ).eq("username", credentials.username).execute()

        return {"message": f"Password for '{credentials.username}' updated successfully by {current_user.get('username')}."}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")

@app.get("/api/admin-panel-fetch-users")
def admin_panel_fetch_users(current_user: dict = Depends(verify_active_session)):
    try:
        if current_user.get("role_id") not in [1, 2]:
            raise HTTPException(
                status_code=403, 
                detail="Access denied. Administrator privileges required."
            )

        supabase_query = (
            supabase.table("users")
            .select("""
                *,
                user_genres_affinity(
                    genre_id,
                    affinity,
                    genres(name)
                ),
                user_directors_affinity(
                    director_id,
                    affinity,
                    directors(name)
                ),
                user_studios_affinity(
                    studio_id,
                    affinity,
                    studios(name)
                )
            """, count="exact")
            .execute()
        )

        users = supabase_query.data
        if not users or len(users) == 0:
            return {"message": "No users found.", "users": []}
            
        return {"users": users}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Fetching users failed: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred while fetching users.")


@app.get("/api/fetch-locked-admins")
def fetch_locked_admins(current_user: dict = Depends(verify_active_session)):
    try:
        if current_user.get("role_id") not in [1, 2]:
            raise HTTPException(
                status_code=403, 
                detail="Access denied. Administrator privileges required."
            )

        supabase_query = (
            supabase.table("accounts")
            .select("*", count="exact")
            .neq("role_id", 1)
            .gte("failed_attempts", 5)
            .execute()
        )

        admins = supabase_query.data
        if not admins or len(admins) == 0:
            return {"message": "No admins found.", "admins": []}
            
        return {"admins": admins}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Fetching admins failed: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred while fetching admins.")
    

@app.get("/api/fetch-admin-dashboard")
def fetch_admin_dashboard(current_user: dict = Depends(verify_active_session)):
    try:
        if current_user.get("role_id") not in [1, 2]:
            raise HTTPException(
                status_code=403, 
                detail="Access denied. Administrator privileges required."
            )

        users_query = (
            supabase.table("users")
            .select("*", count="exact")
            .execute()
        )
        users = users_query.data

        anime_query = (
            supabase.table("anime")
            .select("*", count="exact")
            .limit(0) 
            .execute()
        )
        anime = anime_query.count

        url = "https://graphql.anilist.co"
        response = requests.post(url, json={
            "query": gql.PING_API
        })
        data = response.json()

        return {
            "users": users,
            "anime": anime,
            "api_res": data,
            "timestamp": datetime.now().strftime("%Y-%m-%d %I:%M %p")
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"An error occured while fetching admin dashboard details.: {str(e)}")
        raise HTTPException(status_code=500, detail="Error fetching admin dashboard details.")

@app.post("/api/import-anilist-user/{username}")
def import_anilist_user(username: str, force: bool = False):
    async def generate_progress():
        try:
            yield json.dumps({"step": "supabase_check", "message": "Checking database for username..."}) + "\n"
            await asyncio.sleep(0.1)

            # Construct a supabase query to first check the database for a user.
            supabase_query = (
                supabase.table("users")
                .select("*", count="exact")
                .eq("username", username)
                .execute()
            )

            # Check if the user doesn't exist or has stale data.
            stale = (
                supabase_query.count == 0
                or helpers.hour_difference(supabase_query.data[0]["last_updated"]) >= 24
            )

            if not stale and not force:
               yield json.dumps({"step": "complete", "message": f"User {username} is up to date."}) + "\n"
               return

            # Make a POST request to the AniList API for fresh list data.
            yield json.dumps({"step": "anilist_fetch", "message": "Fetching anime lists from AniList..."}) + "\n"
            url = "https://graphql.anilist.co"
            response = requests.post(url, json={
                "query": gql.IMPORT_USER,
                "variables": {"username": username}
            })

            if response.status_code == 404:
                yield json.dumps({"error": "An AniList account with this username does not exist.", "status_code": 404}) + "\n"
                return
            if response.status_code != 200:
                yield json.dumps({"error": "AniList servers returned an error.", "status_code": 502}) + "\n"
                return

            res_json = response.json()
            if "errors" in res_json or not res_json.get("data") or not res_json["data"].get("User"):
                yield json.dumps({"error": "An AniList account with this username does not exist.", "status_code": 404}) + "\n"
                return

            # Retrieve fields from the data returned by the API.
            yield json.dumps({"step": "parsing", "message": "Parsing anime entries..."}) + "\n"
            data = res_json["data"]
            avatar = data.get("User").get("avatar").get("large")
            user_avg = data.get("User").get("statistics").get("anime").get("meanScore")
            list_data = data.get("MediaListCollection").get("lists")

            # Retrieve all anime from the user's list in preparation for storage.
            raw_anime = [
                {
                    **entry["media"],
                    "user_score": entry.get("score", 0),
                    "user_status": entry.get("status"),
                    "anilist_id": entry["media"].get("id"),
                    "startDate": helpers.format_date(entry["media"].get("startDate")),
                    "endDate": helpers.format_date(entry["media"].get("endDate")),
                    "cover": entry["media"].get("coverImage", {}).get("large")
                }
                for c in list_data if not c.get("isCustomList")
                for entry in c.get("entries", [])
                if entry.get("media", {}).get("status") != "NOT_YET_RELEASED"
            ]

            seen_ids = set()
            all_anime = []
            for anime in raw_anime:
                aid = anime.get("anilist_id")
                if aid not in seen_ids:
                    seen_ids.add(aid)
                    all_anime.append(anime)

            # Check if the user has at least one valid show within their planning list.
            valid_planning_anime = [
                entry for c in list_data if not c.get("isCustomList")
                for entry in c.get("entries", [])
                if entry.get("status") == "PLANNING" 
                and entry.get("media", {}).get("status") != "NOT_YET_RELEASED"
            ]
            if not valid_planning_anime: 
                yield json.dumps({"error": "This AniList account has no valid anime within their planning list.", "status_code": 400 }) + "\n"
                return;

            yield json.dumps({"step": "calculating", "message": "Calculating category affinities..."}) + "\n"
            genre_affinities = calculations.affinity_score(all_anime, "genres", user_avg, "genre")
            tag_affinities = calculations.affinity_score(all_anime, "tags", user_avg, "tag")
            studio_affinities = calculations.affinity_score(all_anime, "studios", user_avg, "studio")
            director_affinities = calculations.affinity_score(all_anime, "staff", user_avg, "director")

            # Seperate insertion into batches.
            BATCH_SIZE = 100
            total_batches = (
                len(all_anime) + BATCH_SIZE - 1
            ) // BATCH_SIZE

            yield json.dumps({"step": "saving", "message": f"Saving data to Supabase in {total_batches} batches..."}) + "\n"

            for batch_index, start in enumerate(range(0, len(all_anime), BATCH_SIZE), start=1):
                batch = all_anime[start:start + BATCH_SIZE]

                yield json.dumps({"step": "saving_batch",
                    "message": (
                        f"Saving batch {batch_index}/{total_batches} "
                        f"({len(batch)} anime)..."
                    ),
                    "batch": batch_index,
                    "total_batches": total_batches
                }) + "\n"

                supabase.rpc(
                    "user_setup",
                    {
                        "p_anime": batch,
                        "p_username": username,
                        "p_avatar": avatar,
                        "p_genres_affinity": [],
                        "p_tags_affinity": [],
                        "p_studios_affinity": [],
                        "p_directors_affinity": [],
                        "p_update_timestamp": False
                    }
                ).execute()

                yield json.dumps({"step": "saving_affinities", "message": "Saving category affinities..."}) + "\n"

                supabase.rpc(
                    "user_setup",
                    {
                        "p_anime": [],
                        "p_username": username,
                        "p_avatar": avatar,
                        "p_genres_affinity": genre_affinities,
                        "p_tags_affinity": tag_affinities,
                        "p_studios_affinity": studio_affinities,
                        "p_directors_affinity": director_affinities,
                        "p_update_timestamp": True
                    }
                ).execute()

            yield json.dumps({"step": "complete", "message": f"User {username} successfully imported."}) + "\n"
            
        except Exception as e:
            logger.error(f"Import failed for '{username}': {str(e)}")
            yield json.dumps({"error": "An unexpected error occurred during import.", "status_code": 500}) + "\n"

    return StreamingResponse(generate_progress(), media_type="application/x-ndjson")

@app.post("/api/delete-anilist-user/{username}")
def delete_anilist_user(username: str):
    try:
        user_res = (
            supabase.table("users")
            .select("user_id, username")
            .eq("username", username)
            .execute()
        )

        if not user_res.data:
            raise HTTPException(status_code=404, detail=f"User '{username}' not found.")
        user_id = user_res.data[0]["user_id"]

        for table in CHILD_TABLES:
            supabase.table(table).delete().eq("user_id", user_id).execute()
        supabase.table("users").delete().eq("user_id", user_id).execute()

        return {
            "message": f"Successfully deleted user '{username}' (ID: {user_id}).",
            "user_id": user_id,
            "username": username,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete user '{username}': {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while deleting the user.",
        )

@app.get("/api/user-exists/{username}")
def user_exists(username: str):
    supabase_query = (
        supabase.table("users")
        .select("*", count="exact")
        .eq("username", username)
        .execute()
    )

    if supabase_query.count == 0:
        raise HTTPException(status_code=404, detail=f"User '{username}' was not found within the database.")

    return {"exists": True, "user": supabase_query.data[0]}

@app.get("/api/anime-carousel")
def anime_carousel():
    """
    Simple query against the database to fetch the 100 most popular anime within the database.
    """
    supabase_query = (
        supabase.table("anime")
        .select("*", count="exact")
        .order("popularity", desc=True)
        .neq("cover", None) 
        .limit(100)
        .execute()
    )

    return supabase_query.data

@app.get("/api/blended-recommendations")
def get_blended_recommendations(usernames: str = Query(..., description="Comma-separated list of usernames")):
    user_list = [u.strip() for u in usernames.split(",") if u.strip()]
    if not user_list:
        raise HTTPException(status_code=400, detail="No usernames provided.")

    # fetch user IDs and metadata in bulk
    users_res = (
        supabase.table("users")
        .select("user_id, username, last_updated, pfp")
        .in_("username", user_list)
        .execute()
    )
    if not users_res or not users_res.data:
        raise HTTPException(status_code=404, detail="None of the specified users were found.")

    found_users = users_res.data
    user_ids = [int(u["user_id"]) for u in found_users if u.get("user_id") is not None]
    primary_user = found_users[0]
    group_users = [
        {
            "username": u["username"],
            "pfp": u.get("pfp") or 'https://s4.anilist.co/file/anilistcdn/user/avatar/large/b535745-ucaA3muNCFk9.jpg'
        }
        for u in found_users
    ]

    exclusion_data = []
    chunk_size = 1000
    start = 0
    
    while True:
        res = (
            supabase.table("users_anime")
            .select("user_id, anime_id, list_status")
            .in_("user_id", user_ids)
            .range(start, start + chunk_size - 1)
            .execute()
        )
        chunk = res.data if res else []
        exclusion_data.extend(chunk)
        
        if len(chunk) < chunk_size:
            break
        start += chunk_size

    excluded_anime_ids = set()
    for item in exclusion_data:
        uid = item.get("user_id")
        aid = item.get("anime_id")
        status = str(item.get("list_status") or "").upper().strip()

        if status not in ["PLANNING", "PAUSED"]:
            excluded_anime_ids.add(aid)

    all_user_anime_res = (
        supabase.table("users_anime")
        .select("""
            user_id,
            anime_id,
            list_status,
            score,
            anime(
                *,
                anime_genres(genres(name)),
                anime_tags(similarity, tags(name)),
                anime_studios(studios(name)),
                anime_directors(directors(name)),
                anilist_recommendations!anilist_recommendations_anime_id_fkey(
                    rank,
                    recommended_anime_id
                )
            )
        """)
        .in_("user_id", user_ids)
        .limit(10000)
        .execute()
    )
    all_items = all_user_anime_res.data if all_user_anime_res else []

    # bulk fetch affinities for all users simultaneously
    genres_res = supabase.table("user_genres_affinity").select("user_id, affinity, genres(name)").in_("user_id", user_ids).execute()
    tags_res = supabase.table("user_tags_affinity").select("user_id, affinity, tags(name)").in_("user_id", user_ids).execute()
    studios_res = supabase.table("user_studios_affinity").select("user_id, affinity, studios(name)").in_("user_id", user_ids).execute()
    directors_res = supabase.table("user_directors_affinity").select("user_id, affinity, directors(name)").in_("user_id", user_ids).execute()

    raw_user_genres = {uid: {} for uid in user_ids}
    raw_user_tags = {uid: {} for uid in user_ids}
    raw_user_studios = {uid: {} for uid in user_ids}
    raw_user_directors = {uid: {} for uid in user_ids}

    for item in genres_res.data or []:
        if item.get("genres") and item.get("affinity"):
            raw_user_genres[item["user_id"]][item["genres"]["name"]] = item["affinity"]["multiplier"]
    for item in tags_res.data or []:
        if item.get("tags") and item.get("affinity"):
            raw_user_tags[item["user_id"]][item["tags"]["name"]] = item["affinity"]["multiplier"]
    for item in studios_res.data or []:
        if item.get("studios") and item.get("affinity"):
            raw_user_studios[item["user_id"]][item["studios"]["name"]] = item["affinity"]["multiplier"]
    for item in directors_res.data or []:
        if item.get("directors") and item.get("affinity"):
            raw_user_directors[item["user_id"]][item["directors"]["name"]] = item["affinity"]["multiplier"]

    # compute composite (averaged) affinities across the user group
    composite_genres = calculations.compute_composite_affinities(list(raw_user_genres.values()))
    composite_tags = calculations.compute_composite_affinities(list(raw_user_tags.values()))
    composite_studios = calculations.compute_composite_affinities(list(raw_user_studios.values()))
    composite_directors = calculations.compute_composite_affinities(list(raw_user_directors.values()))

    # build composite watch history maps & per-user anime status maps
    composite_history_by_studio = {}
    composite_history_by_director = {}
    user_anime_maps = {uid: {} for uid in user_ids}
    all_popularities = []

    for item in all_items:
        uid = item["user_id"]
        anime_id = item["anime_id"]
        status = item.get("list_status")
        score = item.get("score")
        history_anime = item.get("anime")

        user_anime_maps[uid][anime_id] = {"status": status, "score": score}

        if history_anime and history_anime.get("popularity") is not None:
            all_popularities.append(history_anime["popularity"])

        if not history_anime or score is None or score <= 0:
            continue

        anime_entry = {
            "title": history_anime.get("title"),
            "anilist_id": history_anime.get("anilist_id"),
            "cover": history_anime.get("cover"),
            "user_score": score
        }

        for relation in history_anime.get("anime_studios", []):
            s_name = relation.get("studios", {}).get("name")
            if s_name:
                composite_history_by_studio.setdefault(s_name, []).append(anime_entry)

        for relation in history_anime.get("anime_directors", []):
            d_name = relation.get("directors", {}).get("name")
            if d_name:
                composite_history_by_director.setdefault(d_name, []).append(anime_entry)

    for shows in composite_history_by_studio.values():
        shows.sort(key=lambda s: s["user_score"], reverse=True)
    for shows in composite_history_by_director.values():
        shows.sort(key=lambda s: s["user_score"], reverse=True)

    composite_max_popularity = max(all_popularities, default=1)

    candidate_items_map = {}
    candidate_planning_users = {} 

    for item in all_items:
        anime_id = item.get("anime_id")
        
        # Check against absolute lightweight exclusion set
        if anime_id in excluded_anime_ids:
            continue

        anime = item.get("anime")
        if not anime:
            continue

        status = str(item.get("list_status") or "").upper().strip()
        if status in ["PLANNING", "PAUSED"]:
            candidate_planning_users.setdefault(anime_id, set()).add(item["user_id"])
            if anime_id not in candidate_items_map:
                candidate_items_map[anime_id] = item

    # calculate desirability for candidates using the composite virtual user profile
    blended_list = []
    OVERLAP_BOOST_FACTOR = 0.2

    for anime_id, item in candidate_items_map.items():
        anime = item.get("anime")
        if not anime:
            continue

        genres = [r["genres"]["name"] for r in anime.get("anime_genres", []) if r.get("genres")]
        tags = [{"name": r["tags"]["name"], "similarity": r["similarity"]} for r in anime.get("anime_tags", []) if r.get("tags")]
        studios = [r["studios"]["name"] for r in anime.get("anime_studios", []) if r.get("studios")]
        directors = [r["directors"]["name"] for r in anime.get("anime_directors", []) if r.get("directors")]

        # aggregate AniList recommendations across all users in the group
        anilist_recs = []
        for rec in anime.get("anilist_recommendations", []):
            rec_id = rec["recommended_anime_id"]
            watched_entry = None
            for uid in user_ids:
                match = user_anime_maps[uid].get(rec_id)
                if match and (match.get("status") or match.get("score")):
                    watched_entry = match
                    if match.get("score") is not None and match.get("score") > 0:
                        break
            anilist_recs.append({
                "rank": rec["rank"],
                "score": watched_entry["score"] if watched_entry else None,
                "status": watched_entry["status"] if watched_entry else None
            })

        clean_anime = dict(anime)
        clean_anime.pop("anime_genres", None)
        clean_anime.pop("anime_tags", None)
        clean_anime.pop("anime_studios", None)
        clean_anime.pop("anime_directors", None)
        clean_anime.pop("anilist_recommendations", None)

        desirability_obj = calculations.calculate_desirability(
            clean_anime,
            composite_max_popularity,
            anilist_recs,
            genres,
            tags,
            studios,
            directors,
            composite_genres,
            composite_tags,
            composite_studios,
            composite_directors,
            user_history_by_studio=composite_history_by_studio,
            user_history_by_director=composite_history_by_director
        )

        overlap_count = len(candidate_planning_users.get(anime_id, set()))
        base_score = desirability_obj.get("total_score", 0)
        boost_multiplier = 1.0 + (OVERLAP_BOOST_FACTOR * max(0, overlap_count - 1))
        final_score = base_score * boost_multiplier
        desirability_obj["total_score"] = round(final_score, 4)
        desirability_obj["overlap_count"] = overlap_count

        anime_payload = {
            **clean_anime,
            "genres": genres,
            "tags": tags,
            "studios": studios,
            "list_status": item["list_status"],
            "anilist_recs": anilist_recs,
            "desirability": desirability_obj
        }
        blended_list.append(anime_payload)

    # sort by score descending and assign ranks
    ranked_anime = sorted(blended_list, key=lambda x: x["desirability"]["total_score"], reverse=True)
    for index, anime in enumerate(ranked_anime):
        anime["rank"] = index + 1

    return {
        "last_updated": primary_user.get("last_updated"),
        "group_users": group_users,
        "planning_anime": ranked_anime
    }

@app.get("/api/fetch-planning-data/{username}")
def fetch_planning_data(username: str):
    """
        Calls the Supabase database to fetch the anime within a user's list with the "Planning" or "Paused" status.

        args:
            username (str): the AniList username to import.
        
        returns:
            last_updated (timestamp): indicates the last update to the user's profile data.
            planning_anime (Object): contains data pertaining to an anime, as well as the user's relation to it.
    """

    user_res = (
        supabase.table("users")
        .select("user_id, last_updated, pfp", count="exact")
        .eq("username", username)
        .maybe_single()
        .execute()
    )

    if not user_res or not user_res.data:
        raise HTTPException(status_code=404, detail=f"User '{username}' not found.")

    data = user_res.data
    user_id, pfp = data["user_id"], data["pfp"]

    # Fetch PLANNING or PAUSED anime within the user's list. 
    # Also fetch genres, tags, studios, director and AniList's recommendations for each anime.
    planning_res = (
        supabase.table("users_anime")
        .select("""
            list_status,
            anime(
                *,
                anime_genres(genres(name)),
                anime_tags(similarity, tags(name)),
                anime_studios(studios(name)),
                anime_directors(directors(name)),
                anilist_recommendations!anilist_recommendations_anime_id_fkey(
                    rank,
                    recommended_anime_id
                )
            )
        """)
        .eq("user_id", user_id)
        .in_("list_status", ["PLANNING", "PAUSED"])
        .execute()
    )

    # Fetch the user's entire anime list.
    user_anime_res = (
        supabase.table("users_anime")
        .select("""
            anime_id,
            list_status,
            score,
            anime(
                popularity,
                title,
                cover,
                anilist_id,
                anime_studios(studios(name)),
                anime_directors(directors(name))
            )
        """)
        .eq("user_id", user_id)
        .execute()
    )

    excluded_anime_ids = [
        item["anime_id"] for item in user_anime_res.data
        if item.get("list_status") not in ["PLANNING", "PAUSED"]
    ]

    user_history_by_studio = {}
    user_history_by_director = {}

    for item in user_anime_res.data:
        score = item.get("score")
        history_anime = item.get("anime")

        if not history_anime or score is None or score <= 0:
            continue

        anime = {
            "title": history_anime.get("title"),
            "anilist_id": history_anime.get("anilist_id"),
            "cover": history_anime.get("cover"),
            "user_score": score
        }

        # Index this anime under each studio associated with it.
        for relation in history_anime.get("anime_studios", []):
            studio = relation.get("studios")
            if not studio or not studio.get("name"):
                continue

            name = studio["name"]
            user_history_by_studio.setdefault(name, []).append(anime)

        # Index this anime under each director associated with it.
        for relation in history_anime.get("anime_directors", []):
            director = relation.get("directors")
            if not director or not director.get("name"):
                continue

            name = director["name"]
            user_history_by_director.setdefault(name, []).append(anime)

    # Put the highest-rated anime first for each studio/director.
    for history in (user_history_by_studio, user_history_by_director):
        for shows in history.values():
            shows.sort(key=lambda show: show["user_score"], reverse=True)

    user_anime = {
        item["anime_id"]: {
            "status": item["list_status"],
            "score": item["score"]
        }
        for item in user_anime_res.data
    }

    # Find the most popular show in a user's list, used to normalize the popularity component of the base desirability score.
    max_popularity = max((
        item["anime"]["popularity"]
        for item in user_anime_res.data
        if item.get("anime") and item["anime"].get("popularity") is not None), default=1)

    # Fetch the user's genre affinities.
    genre_affinity_res = (
        supabase.table("user_genres_affinity")
        .select("genre_id, affinity, genres(name)")
        .eq("user_id", user_id)
        .execute()
    )
    genre_affinities = {
        item["genres"]["name"]: item["affinity"]["multiplier"]
        for item in genre_affinity_res.data
        if item.get("genres") and item.get("affinity")
    }

    # Fetch the user's tag affinities.
    tag_affinity_res = (
        supabase.table("user_tags_affinity")
        .select("tag_id, affinity, tags(name)")
        .eq("user_id", user_id)
        .execute()
    )
    tag_affinities = {
        item["tags"]["name"]: item["affinity"]["multiplier"]
        for item in tag_affinity_res.data
        if item.get("tags") and item.get("affinity")
    }

    # Fetch the user's studio affinities.
    studio_affinity_res = (
        supabase.table("user_studios_affinity")
        .select("studio_id, affinity, studios(name)")
        .eq("user_id", user_id)
        .execute()
    )
    studio_affinities = {
        item["studios"]["name"]: item["affinity"]["multiplier"]
        for item in studio_affinity_res.data
        if item.get("studios") and item.get("affinity")
    }

    # Fetch the user's director affinities.
    director_affinity_res = (
        supabase.table("user_directors_affinity")
        .select("director_id, affinity, directors(name)")
        .eq("user_id", user_id)
        .execute()
    )
    director_affinities = {
        item["directors"]["name"]: item["affinity"]["multiplier"]
        for item in director_affinity_res.data
        if item.get("directors") and item.get("affinity")
    }

    # Build the list of anime.
    anime_list = []
    for item in planning_res.data:
        anime = item.get("anime")
        if not anime:
            continue

        # Extract genres
        genres = [
            relation["genres"]["name"]
            for relation in anime.get("anime_genres", [])
            if relation.get("genres")
        ]

        # Extract tags
        tags = [
            {
                "name": relation["tags"]["name"],
                "similarity": relation["similarity"]
            }
            for relation in anime.get("anime_tags", [])
            if relation.get("tags")
        ]

        # Extract studios
        studios = [
            relation["studios"]["name"]
            for relation in anime.get("anime_studios", [])
            if relation.get("studios")
        ]

        # Extract directors
        directors = [
            relation["directors"]["name"]
            for relation in anime.get("anime_directors", [])
            if relation.get("directors")
        ]

        # Extract data pertaining to recommendations on the AniList page of an anime.
        anilist_recommendations = []
        for rec in anime.get("anilist_recommendations", []):
            watched = user_anime.get(rec["recommended_anime_id"])
        
            anilist_recommendations.append({
                "rank": rec["rank"],
                "score": watched["score"] if watched else None,
                "status": watched["status"] if watched else None
        })

        # Remove the raw relationship data from the anime object.
        anime.pop("anime_genres", None)
        anime.pop("anime_tags", None)
        anime.pop("anime_studios", None)
        anime.pop("anime_directors", None)
        anime.pop("anilist_recommendations", None)

        # Build the response object and calculate its final desirability.
        anime_list.append({
            **anime,
            "genres": genres,
            "tags": tags,
            "studios": studios,
            "list_status": item["list_status"],
            "anilist_recs": anilist_recommendations, 
            "desirability": calculations.calculate_desirability(
                anime,
                max_popularity,
                anilist_recommendations,
                genres,
                tags,
                studios,
                directors,
                genre_affinities,
                tag_affinities,
                studio_affinities,
                director_affinities,
                user_history_by_studio=user_history_by_studio,
                user_history_by_director=user_history_by_director
            )
        })
        
    return {"last_updated": data["last_updated"], "planning_anime": anime_list, "pfp": pfp, "excluded_anime_ids": excluded_anime_ids}

@app.get("/api/fetch-anilist-details/{anime_id}")
def get_anilist_details(anime_id: int):
    try:
        url = "https://graphql.anilist.co"
        response = requests.post(url, json={
            "query": gql.MEDIA_INFORMATION,
            "variables": {"anime_id": anime_id}
        })

        if response.status_code != 200:
            raise HTTPException(status_code=502, detail="Failed to reach AniList API")
            
        data = response.json()
        
        if "errors" in data or not data.get("data", {}).get("Media"):
            raise HTTPException(status_code=404, detail="Anime not found on AniList")
            
        return data["data"]["Media"]

    except Exception as e:
        logger.error(f"AniList fetch failed for ID {anime_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Error fetching details from AniList.")

@app.get("/api/fetch-all-anime")
def fetch_all_anime():
    try:
        anime_res = (
            supabase.table("anime")
            .select("*, anime_genres(genres(*))")
            .neq("title", "null")
            .execute()
        )

        rows = []
        for item in anime_res.data or []:
            genres = [
                link["genres"]
                for link in item.pop("anime_genres", []) or []
                if link.get("genres")
            ]
            rows.append({**item, "genres": genres})

        return rows

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to fetch all anime from Supabase: %s", e)
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching anime from Supabase: {str(e)}"
        )

@app.get("/api/genres")
def fetch_genres():
    try:
        res = (
            supabase.table("genres")
            .select("*")
            .execute()
        )

        return res.data

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to fetch all genres from Supabase: %s", e)
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching genres from Supabase: {str(e)}"
        )


@app.patch("/api/anime/{anime_id}")
def update_anime(anime_id: int, payload: dict = Body(...)):
    try:
        has_genres = "genre_ids" in payload and isinstance(payload["genre_ids"], list)
        genre_ids = (
            list(dict.fromkeys(int(gid) for gid in payload["genre_ids"] if gid is not None))
            if has_genres
            else None
        )

        update_data = {
            k: v for k, v in payload.items()
            if k in UPDATE_FIELDS and v is not None
        }

        if "title" in update_data and isinstance(update_data["title"], dict):
            existing_res = (
                supabase.table("anime")
                .select("title")
                .eq("anime_id", anime_id)
                .single()
                .execute()
            )
            current_title = (existing_res.data or {}).get("title") or {}
            clean_title = {
                tk: tv for tk, tv in update_data["title"].items()
                if tk in {"romaji", "english"} and tv is not None
            }
            update_data["title"] = {**current_title, **clean_title}

        if not update_data and not has_genres:
            raise HTTPException(status_code=400, detail="No valid fields provided to update.")

        updated_anime = None
        if update_data:
            res = (
                supabase.table("anime")
                .update(update_data)
                .eq("anime_id", anime_id)
                .execute()
            )
            if not res.data:
                raise HTTPException(status_code=404, detail=f"Anime with ID {anime_id} not found.")
            updated_anime = res.data[0]
        else:
            existing_anime_res = (
                supabase.table("anime")
                .select("*")
                .eq("anime_id", anime_id)
                .single()
                .execute()
            )
            if not existing_anime_res.data:
                raise HTTPException(status_code=404, detail=f"Anime with ID {anime_id} not found.")
            updated_anime = existing_anime_res.data

        if has_genres:
            supabase.table("anime_genres").delete().eq("anime_id", anime_id).execute()
            if genre_ids:
                rows_to_insert = [
                    {"anime_id": anime_id, "genre_id": gid}
                    for gid in genre_ids
                ]
                supabase.table("anime_genres").insert(rows_to_insert).execute()
                
        genres_res = (
            supabase.table("anime_genres")
            .select("genre_id, genres(*)")
            .eq("anime_id", anime_id)
            .execute()
        )
        updated_anime["genres"] = [
            {**(row.get("genres") or {}), "genre_id": row["genre_id"]}
            for row in (genres_res.data or [])
        ]

        return updated_anime
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to update anime %s in Supabase: %s", anime_id, e)
        raise HTTPException(
            status_code=500,
            detail=f"Error updating anime in Supabase: {str(e)}",
        )