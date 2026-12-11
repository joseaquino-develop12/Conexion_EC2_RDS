from flask import Blueprint, render_template
from app.services.menu_service import get_all_dishes, get_days_catalog

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    """Render the home page with hero slider and featured dishes."""
    dishes = get_all_dishes()
    return render_template("main/home.html", dishes=dishes)


@main_bp.route("/about")
def about():
    """Render the Mission, Vision, and Culinary Philosophy page."""
    return render_template("main/about.html")


@main_bp.route("/schedule")
def schedule():
    """Render the weekly menu availability and specials calendar."""
    dishes = get_all_dishes()
    days = get_days_catalog()
    return render_template("main/schedule.html", dishes=dishes, days=days)
