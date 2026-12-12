"""HTTP routes: dashboard with schedule editor, and settings page."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from thermohome.events import run_control_cycle
from thermohome.extensions import db
from thermohome.forms import SettingsForm, parse_week
from thermohome.models import Settings, load_week, save_week
from thermohome.units import TemperatureUnit, to_display

bp = Blueprint("views", __name__)


@bp.get("/")
def index():
    settings = Settings.get()
    return render_template(
        "index.html",
        week=load_week(),
        unit=settings.temperature_unit,
        to_display=to_display,
    )


@bp.post("/schedule")
def save_schedule():
    # The CSRF token is checked globally by CSRFProtect; the per-day fields
    # are dynamic, so they are parsed by hand rather than with WTForms.
    try:
        week = parse_week(request.form, Settings.get().temperature_unit)
    except ValueError as error:
        flash(str(error), "danger")
        return redirect(url_for("views.index"))
    save_week(week)
    run_control_cycle(force_notify=True)
    flash("Schedule saved.", "success")
    return redirect(url_for("views.index"))


@bp.route("/settings", methods=["GET", "POST"])
def settings():
    current = Settings.get()
    form = SettingsForm(obj=current)
    if not form.is_submitted():
        form.temperature_unit.data = current.temperature_unit.value

    if form.validate_on_submit():
        current.temperature_unit = TemperatureUnit(form.temperature_unit.data)
        current.read_interval_seconds = form.read_interval_seconds.data
        current.min_delta_celsius = float(form.min_delta_celsius.data)
        current.hysteresis_celsius = float(form.hysteresis_celsius.data)
        current.temperature_offset = float(form.temperature_offset.data)
        current.humidity_offset = float(form.humidity_offset.data)
        db.session.commit()
        run_control_cycle(force_notify=True)
        flash("Settings saved.", "success")
        return redirect(url_for("views.index"))

    return render_template("settings.html", form=form)
