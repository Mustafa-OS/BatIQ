"""Metric definitions: the documented contract for every number BatIQ shows.

Each definition states the coaching question it answers, the exact formula
and angle convention, the event or window it is measured at, the measurement
method (2D image plane vs. monocular 3D estimate), its confidence floor/cap,
and its known limitations. The API serves this catalogue verbatim so the UI's
"how measured" panels and the docs never drift from the implementation.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Literal

Method = Literal["2d_image_plane", "2d_stabilized", "monocular_3d_estimate"]

METHOD_LABELS: dict[str, str] = {
    "2d_image_plane": "2D image-plane measurement",
    "2d_stabilized": "2D measurement in a camera-motion-compensated frame",
    "monocular_3d_estimate": "Estimate from the pose model's single-camera 3D landmarks",
}


@dataclass(frozen=True)
class MetricDefinition:
    key: str
    action: Literal["batting"]
    label: str
    short_label: str
    unit: str
    coaching_question: str
    what_it_means: str
    how_measured: str
    formula: str
    convention: str
    phase_or_window: str
    method: Method
    method_version: str
    confidence_floor: float
    confidence_cap: float
    limitations: tuple[str, ...]
    references: tuple[str, ...] = field(default_factory=tuple)
    higher_is: Literal["neutral", "context"] = "neutral"
    # Camera views that can produce this value ("side_on", "oblique", "end_on"). Used to say
    # plainly when a value needs a different camera position.
    views: tuple[str, ...] = ("side_on", "oblique", "end_on")
    # Published lab values for context, each with its source. They come from marker-based
    # motion capture, so they frame a video estimate; they are never a target or a grade.
    reference_values: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["method_label"] = METHOD_LABELS[self.method]
        d["limitations"] = list(self.limitations)
        d["references"] = list(self.references)
        d["views"] = list(self.views)
        d["reference_values"] = list(self.reference_values)
        return d


_XF_LIMIT = (
    "A video estimate, not the lab X-factor: the turn is read from how wide the hips and shoulders look in the picture, so trunk "
    "lean, loose clothing and the arms or bat crossing the hips can move it by several degrees. Treat one swing as a rough reading "
    "and compare swings filmed the same way."
)
_LAB_DIFFERS = (
    "Labs measure the pelvis and thorax with skin markers; the app uses hip and shoulder landmarks. The shoulder line also moves "
    "with the shoulder blades, so values are not interchangeable with published numbers."
)
_NOT_POWER = (
    "A movement measure, not a power score: more is not automatically better. The link to bat speed comes from comparing "
    "different batters in a lab (20 players), not from changing one batter's technique."
)
_BAT_NOT_TRACKED = "The bat and ball are not tracked: impact is estimated from the hands, so values tied to impact move with that marker."
_MACHINE = "Separation changes with how the ball is delivered: values against a bowling machine or throw-downs may differ from a live bowler."
_BACK = "If you have back pain, don't chase a bigger turn; speak to a physio or coach."

PEPLOE_2019 = (
    "Peploe, McErlain-Naylor, Harland & King (2019). Relationships between technique and bat speed, post-impact ball speed, "
    "and carry distance during a range hitting task in cricket. Human Movement Science 63:34–44. doi:10.1016/j.humov.2018.11.004"
)
PEPLOE_2017 = (
    "Peploe, McErlain-Naylor, Harland & King (2017). Relationships between hitting technique and ball carry distance in cricket. "
    "35th ISBS Conference, Cologne, pp. 1044–1047"
)
MCERLAIN_2021 = (
    "McErlain-Naylor, Peploe, Grimley, Deshpande, Felton & King (2021). Comparing power hitting kinematics between skilled male "
    "and female cricket batters. Journal of Sports Sciences 39(21):2393–2400. doi:10.1080/02640414.2021.1934289"
)
ALWAY_2022 = (
    "Alway, Peploe, King, Wedatilake, Finch & McErlain-Naylor (2022). Elite female cricket power-hitting batting technique "
    "differs between fast and spin bowling deliveries. ISBS Proceedings Archive 40(1)"
)
MCERLAIN_2020 = (
    "McErlain-Naylor, Peploe, Grimley, Harland & King (2020). The effect of delivery method on cricket batting upper-body "
    "kinematics. ISBS Proceedings Archive 38(1):664–668"
)

DEFINITIONS: dict[str, MetricDefinition] = {}


def _add(d: MetricDefinition) -> None:
    DEFINITIONS[d.key] = d


_ROT_CONVENTION = (
    "Seen from above. Each line is measured from pointing at the camera, which is side-on as in the stance when filmed down "
    "the pitch: + = turned open. X-factor = hips − shoulders: + when the shoulders are turned further back (more closed) than "
    "the hips, − when the shoulders have turned past the hips. Filmed at an angle, the camera's offset cancels out of the X-factor."
)
_ROT_VIEWS = ("end_on", "oblique")
_ROT_HOW = (
    "Read from the picture. Filmed down the pitch, the hip line (back hip → front hip) and the shoulder line start out pointing "
    "at the lens, and as each one turns, its width in the picture grows with the sine of the turn; the left-right order of its two "
    "points gives the direction. The full width comes from the frame where the batter turns square to the camera (or from the "
    "batter's proportions if they never do). The pose model's own 3D estimate is worked out alongside as a check: when it "
    "disagrees, the confidence drops."
)

_add(
    MetricDefinition(
        key="x_factor_top",
        action="batting",
        label="X-factor at the top of the backlift",
        short_label="X-factor · top",
        unit="°",
        coaching_question="When the bat starts coming down, are my hips already opening while my shoulders stay closed?",
        what_it_means=(
            "Hip–shoulder separation at the moment the hands start down: the angle between your hip line and your shoulder line, "
            "seen from above. Positive means the hips have started opening toward the bowler while the chest stays side-on. "
            "In the lab study this phone value is modelled on, separation at this moment was the strongest single technique "
            "link to bat speed between batters."
        ),
        how_measured=_ROT_HOW,
        formula="X = θ_hips − θ_shoulders at the top of the backlift;  θ = asin(w / W): w = width in the picture, signed toward opening; W = full width",
        convention=_ROT_CONVENTION,
        phase_or_window="Top of the backlift (hands start down)",
        method="2d_image_plane",
        method_version="xfactor-picture-4.0",
        confidence_floor=0.25,
        confidence_cap=0.6,
        limitations=(
            _XF_LIMIT,
            "Only measured filmed down the pitch (behind the bowler) or at an angle: from square-on the turn runs toward the lens and can't be checked.",
            "The top of the backlift is found from the hands, not the bat; adjust the marker if it looks wrong.",
            _LAB_DIFFERS,
            _NOT_POWER,
            _MACHINE,
        ),
        references=(PEPLOE_2019, MCERLAIN_2021, ALWAY_2022, MCERLAIN_2020),
        higher_is="context",
        views=_ROT_VIEWS,
        reference_values=(
            "Men 17.6 ± 8.3°, women 12.4 ± 10.1° (university to international, McErlain-Naylor 2021)",
            "Elite women ≈20° against fast bowling, ≈17° against spin (Alway 2022)",
            "28% of the difference in bat speed between 20 batters (Peploe 2019)",
        ),
    )
)
_add(
    MetricDefinition(
        key="x_factor_max",
        action="batting",
        label="Peak X-factor in the downswing",
        short_label="Peak X-factor",
        unit="°",
        coaching_question="How far do my hips get ahead of my shoulders once the downswing starts?",
        what_it_means=(
            "The largest hip–shoulder separation between the top of the backlift and impact. The hips usually keep opening for "
            "a moment after the hands start down, so the peak comes a little after the top. Cricket values are far smaller than "
            "golf's (about 25° against 60°)."
        ),
        how_measured="The maximum of the X-factor curve between the top of the backlift and estimated impact; how much it grew after the top is shown alongside.",
        formula="X_max = max X(t), t ∈ [top of backlift, impact]",
        convention=_ROT_CONVENTION,
        phase_or_window="Top of the backlift → impact (estimated)",
        method="2d_image_plane",
        method_version="xfactor-picture-4.0",
        confidence_floor=0.25,
        confidence_cap=0.6,
        limitations=(_XF_LIMIT, _BAT_NOT_TRACKED, _LAB_DIFFERS, _NOT_POWER, _BACK),
        references=(PEPLOE_2019, PEPLOE_2017, MCERLAIN_2021, ALWAY_2022),
        higher_is="context",
        views=_ROT_VIEWS,
        reference_values=(
            "25 ± 6° (20 male batters, club to international, Peploe 2019)",
            "Men 24.9 ± 6.8°, women 19.3 ± 7.6° (McErlain-Naylor 2021)",
            "Grew by about 7° after the top of the backlift (McErlain-Naylor 2021)",
        ),
    )
)
_add(
    MetricDefinition(
        key="x_factor_release",
        action="batting",
        label="Separation released by impact",
        short_label="Released by impact",
        unit="°",
        coaching_question="Have my shoulders caught up with my hips by the time I hit the ball?",
        what_it_means=(
            "How much of the peak separation is used up by impact: peak X-factor minus X-factor at impact. Skilled hitters arrive "
            "at the ball with the separation spent, shoulders level with the hips or slightly past them. Holding the shoulders "
            "closed through the ball is not the aim."
        ),
        how_measured="Peak X-factor in the downswing minus the X-factor at estimated impact. The X-factor at impact itself is shown alongside.",
        formula="R = X_max − X(impact)",
        convention=_ROT_CONVENTION + " A positive release means the shoulders turned back toward the hips.",
        phase_or_window="Peak separation → impact (estimated)",
        method="2d_image_plane",
        method_version="xfactor-picture-4.0",
        confidence_floor=0.25,
        confidence_cap=0.5,
        limitations=(_XF_LIMIT, _BAT_NOT_TRACKED, _LAB_DIFFERS, "The direction of the change is more reliable than its exact size."),
        references=(MCERLAIN_2021, ALWAY_2022),
        higher_is="context",
        views=_ROT_VIEWS,
        reference_values=(
            "Men 23.3 ± 7.2°, women 19.6 ± 8.3° (McErlain-Naylor 2021)",
            "X-factor at impact ≈0° in men; −7 ± 7° in elite women (Alway 2022)",
        ),
    )
)


def definitions_for(action: str) -> list[MetricDefinition]:
    return [d for d in DEFINITIONS.values() if d.action == action]
