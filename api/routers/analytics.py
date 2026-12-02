"""api/routers/analytics.py — Analytics and comparison endpoints."""
from __future__ import annotations

import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import get_current_user
from db.database import get_db
from db.models.orm_models import User
from db.repositories.repositories import JobRepository, TestSessionRepository

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/dashboard")
async def dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """FR041–FR043: Dashboard metrics for current user."""
    session_repo = TestSessionRepository(db)
    job_repo     = JobRepository(db)

    total_sessions = await session_repo.count_for_user(current_user.id)
    active_sessions = await session_repo.count_active(current_user.id)
    jobs = await job_repo.get_user_jobs(current_user.id)
    completed = [j for j in jobs if j.status == "COMPLETED"]

    # Compute total time saved using actual timestamps
    total_saved_secs = 0.0
    for j in completed:
        if j.strategy == "exhaustive":
            continue  # skip exhaustive — it's the baseline not the saving
        if j.started_at and j.completed_at:
            actual_secs = (j.completed_at - j.started_at).total_seconds()
        else:
            actual_secs = j.execution_time_seconds or 0
        # Estimate exhaustive would have taken: actual × (total/selected)
        if actual_secs > 0 and (j.selected_mutants or 0) > 0 and (j.total_mutants or 0) > 0:
            est_exhaustive = actual_secs * (j.total_mutants / j.selected_mutants)
            total_saved_secs += max(0, est_exhaustive - actual_secs)

    hours_saved   = int(total_saved_secs // 3600)
    minutes_saved = int((total_saved_secs % 3600) // 60)
    seconds_saved = int(total_saved_secs % 60)

    if hours_saved:
        display = f"{hours_saved}h {minutes_saved}m saved"
    elif minutes_saved:
        display = f"{minutes_saved}m {seconds_saved}s saved"
    else:
        display = f"{seconds_saved}s saved" if seconds_saved else "—"

    return {
        "total_sessions": total_sessions,
        "active_sessions": active_sessions,
        "completed_jobs": len(completed),
        "time_saved_hours":   hours_saved,
        "time_saved_minutes": minutes_saved,
        "time_saved_seconds": seconds_saved,
        "time_saved_display": display,
    }


@router.get("/trend")
async def score_trend(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Score trend over last 14 completed jobs."""
    repo = JobRepository(db)
    jobs = await repo.get_user_jobs(current_user.id)
    completed = [j for j in jobs if j.status == "COMPLETED" and j.strategy == "impt"][-14:]
    return [
        {
            "date": j.completed_at.strftime("%b %d") if j.completed_at else "",
            "score": round(j.mutation_score * 100, 1),
        }
        for j in completed
    ]


@router.get("/reports")
async def reports_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Aggregate stats for the Results & Reports page."""
    from sqlalchemy import select
    from db.models.orm_models import MutationJob, TestSession

    session_repo = TestSessionRepository(db)
    job_repo     = JobRepository(db)

    sessions = await session_repo.get_user_sessions(current_user.id)
    all_jobs  = await job_repo.get_user_jobs(current_user.id)
    primary_jobs = [j for j in all_jobs if j.status == "COMPLETED" and j.strategy != "exhaustive"]

    total_sessions  = len(sessions)
    completed_sessions = [s for s in sessions if s.status == "completed"]

    # Avg mutation score
    scores = [j.mutation_score for j in primary_jobs if j.mutation_score]
    avg_score = (sum(scores) / len(scores)) if scores else 0

    # Avg execution time (seconds)
    times = []
    for j in primary_jobs:
        if j.started_at and j.completed_at:
            times.append((j.completed_at - j.started_at).total_seconds())
        elif j.execution_time_seconds:
            times.append(j.execution_time_seconds)
    avg_time_secs = (sum(times) / len(times)) if times else 0

    # Unique projects tested
    projects = set()
    for s in completed_sessions:
        projects.add(s.foss_project_id or s.upload_filename or s.name)

    # Trend: last 10 completed jobs by date with score
    trend_jobs = sorted(
        [j for j in primary_jobs if j.completed_at and j.mutation_score],
        key=lambda j: j.completed_at
    )[-10:]
    trend = [
        {
            "date": j.completed_at.strftime("%b %d"),
            "score": round(j.mutation_score * 100, 1),
            "session_id": j.session_id,
        }
        for j in trend_jobs
    ]

    # Score distribution buckets
    dist = {"excellent": 0, "good": 0, "average": 0, "poor": 0}
    for j in primary_jobs:
        s = (j.mutation_score or 0) * 100
        if s >= 85:   dist["excellent"] += 1
        elif s >= 70: dist["good"]      += 1
        elif s >= 55: dist["average"]   += 1
        else:         dist["poor"]      += 1

    # Resolve project names for the recent list (FOSS slug or uploaded filename)
    _foss_ids = {getattr(s, "foss_project_id", None) for s in completed_sessions if getattr(s, "foss_project_id", None)}
    _foss_names = {}
    if _foss_ids:
        from db.models.orm_models import FossProject
        from sqlalchemy import select as _sel
        _rows = (await db.execute(_sel(FossProject.id, FossProject.slug).where(FossProject.id.in_(_foss_ids)))).all()
        _foss_names = {r[0]: r[1] for r in _rows}

    # Recent sessions with job data
    recent = []
    for s in sorted(completed_sessions, key=lambda x: x.updated_at or x.created_at, reverse=True)[:5]:
        job = next((j for j in primary_jobs if j.session_id == s.id), None)
        if not job: continue
        elapsed = 0
        if job.started_at and job.completed_at:
            elapsed = (job.completed_at - job.started_at).total_seconds()
        recent.append({
            "session_id":    s.id,
            "name":          s.name,
            "project_name":  _foss_names.get(getattr(s, "foss_project_id", None)) or s.upload_filename,
            "language":      s.language,
            "completed_at":  s.updated_at.isoformat() if s.updated_at else "",
            "mutation_score": round((job.mutation_score or 0) * 100, 1),
            "executed_mutants": job.executed_mutants or 0,
            "total_mutants":    job.total_mutants or 0,
            "execution_secs":   round(elapsed),
            "strategy":         job.strategy or "",
            "time_saved_pct":   round(job.time_saved_pct or 0, 1),
        })

    return {
        "total_tests":    total_sessions,
        "avg_score":      round(avg_score * 100, 1),
        "avg_time_secs":  round(avg_time_secs),
        "projects_tested": len(projects),
        "trend":          trend,
        "distribution":   dist,
        "recent":         recent,
    }


@router.get("/cost")
async def cost_analysis(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Cost Analysis: measured execution time, CPU utilization, memory consumption,
    and storage usage across the user's completed runs, plus the estimated testing
    cost saved versus exhaustive mutation testing and the percentage reduction.

    Cost model (transparent, not a black box): the sandbox allocates a fixed
    2 vCPU / 2 GB container per run, so compute cost is charged on wall-clock
    machine time at COST_PER_HOUR_USD (default $0.09/h, the DigitalOcean droplet
    rate). Exhaustive cost is projected from the measured run at the same rate,
    scaled by total/executed mutants — the same basis used for time-saved.
    """
    import os
    RATE = float(os.getenv("COST_PER_HOUR_USD", "0.09"))
    VCPU = float(os.getenv("SANDBOX_VCPU", "2"))

    job_repo = JobRepository(db)
    jobs     = await job_repo.get_user_jobs(current_user.id)
    completed = [j for j in jobs if j.status == "COMPLETED" and j.strategy != "exhaustive"]

    def _elapsed(j):
        if j.started_at and j.completed_at:
            s = (j.completed_at - j.started_at).total_seconds()
            if s > 0:
                return s
        return float(j.execution_time_seconds or 0)

    actual_secs = est_exhaustive_secs = 0.0
    cpu_secs_total = 0.0
    cpu_jobs = 0
    peak_mem = 0.0
    storage  = 0.0
    util_samples = []

    for j in completed:
        el = _elapsed(j)
        actual_secs += el
        # Projected exhaustive time for the same job (all mutants at the same rate)
        if el > 0 and (j.executed_mutants or 0) > 0 and (j.total_mutants or 0) > 0:
            est_exhaustive_secs += el * (j.total_mutants / j.executed_mutants)
        else:
            est_exhaustive_secs += el
        if j.cpu_seconds is not None:
            cpu_secs_total += float(j.cpu_seconds)
            cpu_jobs += 1
            if el > 0:
                # utilization = CPU-seconds / (wall seconds x vCPUs allocated)
                util_samples.append(min(100.0, (float(j.cpu_seconds) / (el * VCPU)) * 100.0))
        if j.peak_memory_mb is not None:
            peak_mem = max(peak_mem, float(j.peak_memory_mb))
        if j.storage_mb is not None:
            storage += float(j.storage_mb)

    actual_cost = (actual_secs / 3600.0) * RATE
    exhaustive_cost = (est_exhaustive_secs / 3600.0) * RATE
    saved_cost = max(0.0, exhaustive_cost - actual_cost)
    pct_reduction = (round((1 - actual_secs / est_exhaustive_secs) * 100, 1)
                     if est_exhaustive_secs > 0 else 0.0)
    avg_util = round(sum(util_samples) / len(util_samples), 1) if util_samples else None

    return {
        "jobs_measured":        len(completed),
        "jobs_with_resources":  cpu_jobs,   # 0 for runs made before cost tracking
        # Execution time
        "execution_time_secs":       round(actual_secs),
        "exhaustive_time_secs_est":  round(est_exhaustive_secs),
        # Resource usage (measured; None when no instrumented runs yet)
        "cpu_seconds":         round(cpu_secs_total, 1) if cpu_jobs else None,
        "cpu_utilization_pct": avg_util,
        "peak_memory_mb":      round(peak_mem, 1) if peak_mem else None,
        "storage_mb":          round(storage, 1) if storage else None,
        # Cost
        "cost_per_hour_usd":   RATE,
        "actual_cost_usd":     round(actual_cost, 4),
        "exhaustive_cost_usd": round(exhaustive_cost, 4),
        "cost_saved_usd":      round(saved_cost, 4),
        "pct_reduction":       pct_reduction,
    }


@router.get("/compare/{session_id}")
async def compare_strategies(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """FR119–FR128: Return all jobs for a session for comparison and results display."""
    session_repo = TestSessionRepository(db)
    session      = await session_repo.get_by_id(session_id)
    if not session or session.owner_id != current_user.id:
        log.warning("compare: session=%s not found or owner mismatch (session_owner=%s, user=%s)",
                    session_id, session.owner_id if session else None, current_user.id)
        raise HTTPException(status_code=404, detail="Session not found")

    job_repo = JobRepository(db)
    jobs     = await job_repo.get_session_jobs(session_id)
    log.info("compare: session=%s found %d jobs", session_id, len(jobs))

    if not jobs:
        raise HTTPException(status_code=404, detail="No jobs found for this session.")

    # Find primary and exhaustive jobs
    primary_job    = next((j for j in jobs if j.strategy != "exhaustive"), None)
    exhaustive_job = next((j for j in jobs if j.strategy == "exhaustive"), None)

    # Stored ground-truth baseline (from a prior exhaustive run on this FOSS project).
    # When present, we report REAL exhaustive numbers instead of statistical estimates.
    stored_baseline = None
    if exhaustive_job is None and getattr(session, "foss_project_id", None):
        from db.models.orm_models import ExhaustiveBaseline
        from sqlalchemy import select as _sel
        stored_baseline = (await db.execute(
            _sel(ExhaustiveBaseline).where(
                ExhaustiveBaseline.project_id == session.foss_project_id))).scalar_one_or_none()
    has_ground_truth = (exhaustive_job is not None) or (stored_baseline is not None)

    # Compute real time-saved against exhaustive if both ran
    def _elapsed(job) -> float:
        if job is None:
            return 0.0
        try:
            if job.started_at and job.completed_at:
                delta = job.completed_at - job.started_at
                secs = delta.total_seconds()
                if secs > 0:
                    return secs
        except Exception:
            pass
        return float(job.execution_time_seconds or 0)

    primary_exec    = _elapsed(primary_job)
    exhaustive_exec = _elapsed(exhaustive_job)
    if exhaustive_exec == 0 and stored_baseline:
        exhaustive_exec = float(stored_baseline.execution_time_seconds or 0)

    # If exhaustive didn't run (or ran but has 0 time), estimate it:
    # estimated_exhaustive = primary_time × (total / selected)
    # This reflects how long it would take to run ALL mutants at the same rate
    if exhaustive_exec == 0 and primary_job and (primary_job.selected_mutants or 0) > 0:
        ratio = (primary_job.total_mutants or 1) / (primary_job.selected_mutants or 1)
        estimated_exhaustive_exec = primary_exec * ratio
    else:
        estimated_exhaustive_exec = exhaustive_exec

    if primary_exec > 0 and estimated_exhaustive_exec > 0:
        real_time_saved = round((1 - primary_exec / estimated_exhaustive_exec) * 100, 1)
    elif primary_job and (primary_job.time_saved_pct or 0) > 0:
        real_time_saved = round(primary_job.time_saved_pct, 1)
    else:
        real_time_saved = 0.0

    # Compute real correlation if both completed
    primary_score    = (primary_job.mutation_score   or 0) if primary_job   else 0
    exhaustive_score = ((exhaustive_job.mutation_score or 0) if exhaustive_job
                        else (stored_baseline.mutation_score if stored_baseline else 0))
    if primary_score > 0 and exhaustive_score > 0:
        real_correlation = round(1 - abs(primary_score - exhaustive_score) / exhaustive_score, 3)
    else:
        real_correlation = None

    # Without an exhaustive baseline: the same measure, with the exhaustive score
    # estimated by the Wilson interval (Algorithm 4), plus its range over that interval
    est_corr = None
    if not has_ground_truth and primary_job:
        from impt.algorithms.extrapolation import estimate_correlation
        est_corr = estimate_correlation(
            primary_score, primary_job.estimated_score or 0,
            primary_job.ci_lower or 0, primary_job.ci_upper or 0,
        )

    result = {}
    for job in jobs:
        is_primary    = job.strategy != "exhaustive"
        is_exhaustive = job.strategy == "exhaustive"

        # Compute real elapsed time from DB timestamps — most accurate source
        real_exec_secs = _elapsed(job)
        result[job.strategy] = {
            "id":                     job.id,
            "strategy":               job.strategy,
            "status":                 job.status,
            # Scores as fractions (0.0–1.0) — let frontend handle display
            "mutation_score":         job.mutation_score or 0,
            "estimated_score":        job.estimated_score or 0,
            "ci_lower":               job.ci_lower or 0,
            "ci_upper":               job.ci_upper or 0,
            # Timing
            # Timing — derived from DB timestamps, not stored estimate
            "execution_time_seconds":           real_exec_secs,
            "execution_time_min":               round(real_exec_secs / 60, 1),
            "estimated_exhaustive_seconds":     estimated_exhaustive_exec if is_primary else real_exec_secs,
            # Mutant counts
            "executed_mutants":       job.executed_mutants or 0,
            "selected_mutants":       job.selected_mutants or 0,
            "total_mutants":          job.total_mutants or 0,
            "killed_mutants":         job.killed_mutants or 0,
            # Comparison metrics (computed above using both jobs)
            "time_saved_pct":         real_time_saved if is_primary else 0,
            "real_correlation":       real_correlation if is_primary else None,
            "ground_truth":           has_ground_truth,
            "exhaustive_score":       exhaustive_score if is_primary else (job.mutation_score or 0),
            # Estimated correlation (no ground truth): value and its range over
            # the 95% Wilson interval of the exhaustive score
            "estimated_correlation":      est_corr[0] if (is_primary and est_corr) else None,
            "estimated_correlation_low":  est_corr[1] if (is_primary and est_corr) else None,
            "estimated_correlation_high": est_corr[2] if (is_primary and est_corr) else None,
            "operator_stats":         {},
        }

    return result
