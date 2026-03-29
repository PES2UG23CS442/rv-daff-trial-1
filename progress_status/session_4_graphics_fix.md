# RV-DAFF Progress Update - Session 4 (Graphics Stabilization)

**Date:** 2026-03-28  
**Focus:** Gazebo GUI black-screen issue while simulation continued running

---

## Summary

A rendering issue was reported: Gazebo opened but showed a black scene, while ROS topics and experiment execution still worked.

This strongly indicates a **GUI rendering backend issue** (Wayland + Qt/OpenGL path), not a simulation logic failure.

---

## Root-Cause Assessment

### Observed Facts
- Experiment pipeline was running end-to-end (robot control, obstacle spawn, monitor, GA loop).
- `/scan`, `/odom`, `/cmd_vel` were active.
- Gazebo launch logs showed normal startup, world bridge creation, and entity creation.
- No hard simulation crash; issue isolated to visualization path.

### Likely Cause
- Qt5/Gazebo GUI rendering conflict under Wayland session (`XDG_SESSION_TYPE=wayland`), causing black viewport despite active simulation.

---

## Fixes Implemented

### 1) One-click launcher hardened
**File:** `run_experiment.sh`

Added automatic rendering compatibility defaults:
- On Wayland, force Qt to X11 compatibility backend:
  - `QT_QPA_PLATFORM=xcb`
- Enable software rendering by default (can be disabled):
  - `LIBGL_ALWAYS_SOFTWARE=1`
  - `MESA_GL_VERSION_OVERRIDE=3.3`
  - `MESA_GLSL_VERSION_OVERRIDE=330`
- Added console diagnostics for display/session mode.

### 2) Quick test launcher aligned
**File:** `TEST_RUN.sh`

Added the same compatibility environment exports so the quick validation path behaves consistently with one-click execution.

### 3) Manual empty-world launcher aligned
**File:** `scripts/launch_empty_world.sh`

Added the same rendering compatibility exports for manual workflows.

### 4) User documentation updated
**File:** `RUN_GUIDE.md`

Added:
- New note under one-click launch about automatic safe rendering mode.
- Explicit troubleshooting section for: **"Gazebo window is black"** with exact recovery commands.
- Toggle instruction to disable software rendering if desired:
  - `RV_DAFF_SOFTWARE_RENDERING=0 ./run_experiment.sh`

---

## Validation Notes

- Session environment confirmed: `XDG_SESSION_TYPE=wayland`, `DISPLAY=:0`.
- This environment matches the known class of Gazebo/Qt rendering black-screen issues.
- The fix is backward-compatible and keeps simulation behavior unchanged.

---

## Outstanding Documentation Consistency Items

The repo contains historical docs from multiple phases. Some files still mention older assumptions (e.g., Gazebo Classic references and older `/cmd_vel` type notes). Functional execution docs are now corrected in `RUN_GUIDE.md` and launch scripts.

---

## Current Status

✅ **Graphics mitigation integrated in launch paths**  
✅ **Troubleshooting documented for reproducible recovery**  
✅ **Core RV-DAFF experiment pipeline remains operational**
