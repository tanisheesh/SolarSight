"""Session state management."""
import json
from pathlib import Path
import streamlit as st
from typing import Any

PERSISTENCE_DIR = Path(".streamlit_cache")


def init_session_state():
    defaults = {
        "current_page": "Home",
        "analysis_bounds": None,
        "buildings_gdf": None,
        "ranked_buildings": None,
        "selected_building_id": None,
        "analysis_running": False,
        "analysis_log": [],
        "search_results": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v
    _load_from_disk()


def get_state(key: str, default: Any = None) -> Any:
    return st.session_state.get(key, default)


def set_state(key: str, value: Any):
    st.session_state[key] = value


def _load_from_disk():
    f = PERSISTENCE_DIR / "session.json"
    if not f.exists():
        return
    try:
        data = json.loads(f.read_text())
        for k, v in data.items():
            if k not in st.session_state or st.session_state[k] is None:
                st.session_state[k] = v
    except Exception:
        pass


def save_to_disk(keys: list = None):
    # Intentionally not persisting analysis_bounds — user should select fresh each time
    PERSISTENCE_DIR.mkdir(exist_ok=True)
    keys = [k for k in (keys or []) if k != "analysis_bounds"]
    if not keys:
        return
    data = {}
    for k in keys:
        v = st.session_state.get(k)
        try:
            json.dumps(v)
            data[k] = v
        except Exception:
            pass
    try:
        (PERSISTENCE_DIR / "session.json").write_text(json.dumps(data, indent=2))
    except Exception:
        pass


def clear_session_cache():
    f = PERSISTENCE_DIR / "session.json"
    if f.exists():
        f.unlink()
    for k in list(st.session_state.keys()):
        del st.session_state[k]
