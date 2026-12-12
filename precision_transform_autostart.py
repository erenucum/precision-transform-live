# ME_TEXEL_DENSITY_CM_V1
# ME_TEXEL_DENSITY_V2
# ME_PRO_CHECKER_V41
# ME_RESPONSIVE_UI_V3
# ME_UV_DISPLAY_DENSITY_FIX

# Written by the publish tool. Keep the format.
__version__ = "1.0.0"
UPDATE_REPO = "erenucum/precision-transform-live"

import maya.cmds as cmds
import maya.mel as mel
import maya.OpenMayaUI as omui

try:
    from PySide6 import QtCore, QtWidgets, QtGui
    from shiboken6 import wrapInstance
except ImportError:
    from PySide2 import QtCore, QtWidgets, QtGui
    from shiboken2 import wrapInstance


class PrecisionTransformLive:

    NAME = "PrecisionTransformLiveWorkspace"
    ROOT = "PrecisionTransformV2Root"

    def __init__(self):
        self.fields = []
        self.qt_fields = []
        self.updating = False
        self.last_state = None

        self.timer = QtCore.QTimer()
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.refresh)

        self.build()
        self.timer.start()
        self.refresh()

    def stop(self):
        self.timer.stop()

    # ----------------------------
    # SELECTION
    # ----------------------------

    def selection(self):
        return cmds.ls(
            selection=True,
            long=True,
            flatten=True
        ) or []

    def selected_edges(self):
        return [
            item for item in self.selection()
            if ".e[" in item
        ]

    def get_position(self):
        items = self.selection()

        if not items:
            return None

        components = [
            item for item in items if "." in item
        ]

        objects = [
            item for item in items
            if "." not in item
        ]

        if components and objects:
            return None

        points = []

        if components:
            verts = cmds.polyListComponentConversion(
                components,
                toVertex=True
            )

            verts = cmds.ls(
                verts,
                flatten=True,
                long=True
            ) or []

            verts = list(dict.fromkeys(verts))

            # Avoid expensive live updates on huge selections.
            if len(verts) > 2500:
                return None

            for vertex in verts:
                points.append(
                    cmds.pointPosition(
                        vertex,
                        world=True
                    )
                )

        else:
            for obj in objects:
                points.append(
                    cmds.xform(
                        obj,
                        query=True,
                        worldSpace=True,
                        rotatePivot=True
                    )
                )

        if not points:
            return None

        count = float(len(points))

        return [
            sum(p[i] for p in points) / count
            for i in range(3)
        ]

    # ----------------------------
    # LIVE XYZ
    # ----------------------------

    def mode(self):
        return cmds.radioButtonGrp(
            self.mode_control,
            query=True,
            select=True
        )

    def is_editing(self):
        focus = QtWidgets.QApplication.focusWidget()

        if focus is None:
            return False

        for field in self.qt_fields:
            if field is None:
                continue

            if focus == field or field.isAncestorOf(focus):
                return True

        return False

    def set_values(self, values):
        self.updating = True

        try:
            for field, value in zip(
                self.fields, values
            ):
                cmds.floatField(
                    field,
                    edit=True,
                    value=value
                )
        finally:
            self.updating = False

    def refresh(self, *args):
        if self.updating:
            return

        if not cmds.workspaceControl(
            self.NAME, exists=True
        ):
            self.stop()
            return

        if self.is_editing():
            return

        try:
            selection = tuple(self.selection())

            if self.mode() == 2:
                state = (selection, "offset")
                if state != self.last_state:
                    self.set_values([0, 0, 0])
                self.last_state = state
                return

            position = self.get_position()

            state = (
                selection,
                tuple(position) if position else None
            )

            if state != self.last_state:
                self.set_values(
                    position if position else [0, 0, 0]
                )
                self.last_state = state

        except Exception:
            pass

    def change_mode(self, *args):
        self.last_state = None
        self.set_values([0, 0, 0])
        self.refresh()

    def apply(self, axis, *args):
        if self.updating:
            return

        items = self.selection()
        if not items:
            return

        opened = False

        try:
            current = self.get_position()
            if current is None:
                return

            value = cmds.floatField(
                self.fields[axis],
                query=True,
                value=True
            )

            if self.mode() == 1:
                delta = value - current[axis]
            else:
                delta = value

            if abs(delta) > 0.00000001:
                movement = [0.0, 0.0, 0.0]
                movement[axis] = delta

                cmds.undoInfo(openChunk=True)
                opened = True

                cmds.move(
                    movement[0],
                    movement[1],
                    movement[2],
                    *items,
                    relative=True,
                    worldSpace=True
                )

            self.last_state = None

        except Exception as exc:
            self.warning(str(exc))

        finally:
            if opened:
                cmds.undoInfo(closeChunk=True)

            if self.mode() == 2:
                self.set_values([0, 0, 0])
            else:
                self.refresh()

    # ----------------------------
    # UTILITY
    # ----------------------------

    def warning(self, message):
        cmds.warning(
            "Precision Transform: " + str(message)
        )

    def info(self, message):
        cmds.inViewMessage(
            amg=message,
            pos="topCenter",
            fade=True
        )

    def edge_mesh(self, edges):
        meshes = {
            item.split(".e[")[0]
            for item in edges
        }

        if len(meshes) != 1:
            raise ValueError(
                "Select edges from one mesh."
            )

        return list(meshes)[0]

    # ----------------------------
    # CONNECT
    # ----------------------------

    def connect_edges(self, *args):

        import maya.cmds as cmds

        edges = self.selected_edges()

        if len(edges) < 2:
            self.warning(
                "Connect: Select 2 or more parallel edges."
            )
            return

        try:
            mesh = self.edge_mesh(edges)
        except Exception as exc:
            self.warning(str(exc))
            return

        result = cmds.promptDialog(
            title="Precision Connect",
            message="Number of new edge loops:",
            button=["Connect", "Cancel"],
            defaultButton="Connect",
            cancelButton="Cancel",
            dismissString="Cancel",
            text="1"
        )

        if result != "Connect":
            return

        try:
            count = int(
                cmds.promptDialog(
                    query=True,
                    text=True
                ).strip()
            )

            if count < 1 or count > 100:
                raise ValueError(
                    "Enter a number between 1 and 100."
                )

        except Exception:
            self.warning(
                "Connect: Enter a valid number (1-100)."
            )
            return

        undo_open = False
        operation_error = None

        try:
            cmds.undoInfo(openChunk=True)
            undo_open = True

            cmds.select(edges, replace=True)

            # MULTI-LOOP CONNECT
            # Insert evenly spaced loops through
            # a compatible quad edge ring.

            try:
                cmds.polySplitRing(
                    splitType=2,
                    divisions=count,
                    insertWithEdgeFlow=False,
                    constructionHistory=True
                )

            except Exception:

                # Fallback:
                # Maya Connect Components supports
                # adjacent edge selections.
                # It creates a single connecting cut.

                if count != 1:
                    raise RuntimeError(
                        "Multiple loops require a "
                        "continuous quad edge ring."
                    )

                cmds.select(edges, replace=True)

                cmds.polyConnectComponents(
                    constructionHistory=True,
                    insertWithEdgeFlow=False
                )

        except Exception as exc:
            operation_error = exc

        finally:
            if undo_open:
                cmds.undoInfo(closeChunk=True)

        if operation_error is not None:

            # Roll back the unsuccessful operation.
            try:
                cmds.undo()
            except Exception:
                pass

            self.warning(
                "Connect failed: " + str(operation_error)
            )
            return

        self.info(
            "Connect completed - {} division(s)".format(
                count
            )
        )

    # ----------------------------
    # SLICE / MULTI-CUT
    # ----------------------------

    def slice_tool(self, *args):

        import maya.mel as mel

        try:
            mel.eval("dR_multiCutTool;")

            self.info(
                "Multi-Cut active"
            )

        except Exception as exc:
            self.warning(
                "Multi-Cut: " + str(exc)
            )

    # ----------------------------
    # BRIDGE
    # ----------------------------


    def bridge_edges(self, *args):
        import maya.cmds as cmds
        import maya.api.OpenMaya as om
        from collections import Counter, defaultdict

        sel = cmds.ls(
            sl=True, fl=True, long=True
        ) or []

        edges = [x for x in sel if ".e[" in x]
        faces = [x for x in sel if ".f[" in x]

        # Native border edge bridge
        if edges and len(edges) == len(sel):
            try:
                self.edge_mesh(edges)
                cmds.polyBridgeEdge(
                    *edges,
                    divisions=0,
                    constructionHistory=True
                )
            except Exception as exc:
                self.warning(str(exc))
            return

        if (
            len(faces) < 2
            or len(faces) % 2
            or len(faces) != len(sel)
        ):
            self.warning(
                "Select matching front/back faces."
            )
            return

        meshes = {x.split(".f[")[0] for x in faces}

        if len(meshes) != 1:
            self.warning("Select faces on one mesh.")
            return

        if not cmds.undoInfo(q=True, state=True):
            self.warning("Enable Undo first.")
            return

        mesh = next(iter(meshes))

        if cmds.nodeType(mesh) == "mesh":
            mesh = cmds.listRelatives(
                mesh, parent=True, fullPath=True
            )[0]

        def read_mesh():
            shapes = cmds.listRelatives(
                mesh,
                shapes=True,
                noIntermediate=True,
                fullPath=True,
                type="mesh"
            ) or []

            if len(shapes) != 1:
                raise RuntimeError(
                    "Expected one mesh shape."
                )

            s = om.MSelectionList()
            s.add(shapes[0])
            fn = om.MFnMesh(s.getDagPath(0))

            pts = fn.getPoints(om.MSpace.kWorld)

            polys = [
                list(fn.getPolygonVertices(i))
                for i in range(fn.numPolygons)
            ]

            return fn, pts, polys

        def key(p):
            return (
                round(p.x, 6),
                round(p.y, 6),
                round(p.z, 6)
            )

        def signature(loop):
            return tuple(sorted(loop))

        def canonical(loop):
            return min(
                tuple(loop[i:] + loop[:i])
                for i in range(len(loop))
            )

        def opposite(a, b):
            return canonical(a) == canonical(
                list(reversed(b))
            )

        def validate(loops):

            usage = defaultdict(list)
            signatures = set()

            for loop in loops:

                if len(set(loop)) != len(loop):
                    raise RuntimeError(
                        "Degenerate polygon."
                    )

                sig = signature(loop)

                if sig in signatures:
                    raise RuntimeError(
                        "Overlapping polygon detected."
                    )

                signatures.add(sig)

                for i, v in enumerate(loop):
                    w = loop[(i + 1) % len(loop)]
                    e = tuple(sorted((v, w)))
                    usage[e].append((v, w))

            for entries in usage.values():

                if len(entries) != 2:
                    raise RuntimeError(
                        "Result would contain open or "
                        "non-manifold edges."
                    )

                a, b = entries

                if a != (b[1], b[0]):
                    raise RuntimeError(
                        "Inconsistent polygon winding."
                    )

        try:
            fn, pts, polys = read_mesh()

            point_keys = [key(p) for p in pts]

            # Avoid ambiguous vertex tracking.
            if len(set(point_keys)) != len(point_keys):
                raise RuntimeError(
                    "Coincident vertices found. "
                    "Run Mesh Check first."
                )

            ids = [
                int(f.rsplit(".f[", 1)[1][:-1])
                for f in faces
            ]

            # Face mode expects a closed solid.
            validate(polys)

            data = {}

            for fid in ids:

                loop = polys[fid]

                if len(loop) != 4:
                    raise RuntimeError(
                        "Bridge V6 expects quad faces."
                    )

                center = om.MVector(
                    sum(pts[v].x for v in loop) / 4,
                    sum(pts[v].y for v in loop) / 4,
                    sum(pts[v].z for v in loop) / 4
                )

                normal = fn.getPolygonNormal(
                    fid, om.MSpace.kWorld
                ).normal()

                data[fid] = (loop, center, normal)

            # -------------------------------------
            # MATCH OPPOSITE FACE LOOPS
            # -------------------------------------

            candidates = defaultdict(list)

            for i, fa in enumerate(ids):

                a, ca, na = data[fa]

                for fb in ids[i + 1:]:

                    b, cb, nb = data[fb]

                    if na * nb > -0.95:
                        continue

                    if set(a) & set(b):
                        continue

                    delta = cb - ca

                    # Both surfaces must face outward.
                    if delta * na >= -0.000001:
                        continue

                    lateral = (
                        delta - na * (delta * na)
                    ).length()

                    shortest = min(
                        (pts[a[k]] -
                         pts[a[(k+1) % 4]]).length()
                        for k in range(4)
                    )

                    tolerance = max(
                        0.00001, shortest * 0.02
                    )

                    if lateral > tolerance:
                        continue

                    reverse_b = list(reversed(b))
                    options = []

                    for shift in range(4):

                        aligned = (
                            reverse_b[shift:] +
                            reverse_b[:shift]
                        )

                        error = max(
                            (pts[vb] - pts[va] - delta)
                            .length()
                            for va, vb in zip(a, aligned)
                        )

                        options.append((error, aligned))

                    error, aligned = min(
                        options, key=lambda x: x[0]
                    )

                    if error > tolerance:
                        continue

                    candidates[fa].append(
                        (fb, a, aligned)
                    )

                    candidates[fb].append(
                        (fa, aligned, a)
                    )

            pairs = []
            used = set()

            for fid in ids:

                if fid in used:
                    continue

                matches = candidates[fid]

                if len(matches) != 1:
                    raise RuntimeError(
                        "Missing or ambiguous face pair."
                    )

                other, a, b = matches[0]

                if len(candidates[other]) != 1:
                    raise RuntimeError(
                        "Ambiguous opposite face."
                    )

                pairs.append((a, b))
                used.update((fid, other))

            # -------------------------------------
            # PLAN NEW TOPOLOGY BEFORE EDITING
            # -------------------------------------

            remove = set(ids)
            pending = {}

            for a, b in pairs:

                for i in range(4):

                    j = (i + 1) % 4

                    quad = [
                        a[i], a[j], b[j], b[i]
                    ]

                    sig = signature(quad)

                    # Adjacent selected holes share
                    # an internal wall. Cancel it.

                    if sig in pending:

                        if not opposite(
                            pending[sig], quad
                        ):
                            raise RuntimeError(
                                "Conflicting bridge faces."
                            )

                        del pending[sig]

                    else:
                        pending[sig] = quad

            # Remove matching existing inner walls
            # instead of creating duplicate surfaces.

            existing = {
                signature(loop): fid
                for fid, loop in enumerate(polys)
                if fid not in remove
            }

            for sig, quad in list(pending.items()):

                if sig not in existing:
                    continue

                fid = existing[sig]

                if not opposite(polys[fid], quad):
                    raise RuntimeError(
                        "Existing wall orientation conflict."
                    )

                remove.add(fid)
                del pending[sig]

            retained = [
                loop for fid, loop in enumerate(polys)
                if fid not in remove
            ]

            planned = retained + list(pending.values())

            # Validate all planned connections
            # before modifying the actual mesh.

            validate(planned)

            retained_vertices = {
                v for loop in retained for v in loop
            }

            required_vertices = {
                v for loop in pending.values()
                for v in loop
            }

            if not required_vertices.issubset(
                retained_vertices
            ):
                raise RuntimeError(
                    "Required vertices would disappear."
                )

            expected = Counter(
                canonical([point_keys[v] for v in loop])
                for loop in planned
            )

            before = Counter(
                canonical([point_keys[v] for v in loop])
                for loop in polys
            )

            new_quads = [
                [point_keys[v] for v in loop]
                for loop in pending.values()
            ]

        except Exception as exc:
            self.warning("Bridge V6: " + str(exc))
            return

        # -----------------------------------------
        # APPLY THE VALIDATED TOPOLOGY
        # -----------------------------------------

        chunk = "ME Bridge V6"
        changed = False
        error = None

        cmds.undoInfo(
            openChunk=True,
            chunkName=chunk
        )

        try:

            remove_faces = [
                "{}.f[{}]".format(mesh, fid)
                for fid in sorted(remove)
            ]

            cmds.polyDelFacet(
                *remove_faces,
                constructionHistory=True
            )

            changed = True

            for quad in new_quads:

                fn, pts, current_polys = read_mesh()

                lookup = {}

                for vid, p in enumerate(pts):

                    k = key(p)

                    if k in lookup:
                        raise RuntimeError(
                            "Ambiguous vertex position."
                        )

                    lookup[k] = vid

                vertex_ids = [
                    lookup[k] for k in quad
                ]

                cmds.select(mesh, replace=True)

                cmds.polyAppendVertex(
                    append=vertex_ids,
                    texture=1,
                    constructionHistory=True
                )

            fn, pts, final_polys = read_mesh()

            validate(final_polys)

            actual = Counter(
                canonical([key(pts[v]) for v in loop])
                for loop in final_polys
            )

            if actual != expected:
                raise RuntimeError(
                    "Result differs from planned topology."
                )

            cmds.select(mesh, replace=True)

        except Exception as exc:
            error = exc

        finally:
            cmds.undoInfo(closeChunk=True)

        if error is not None:

            if changed:
                try:
                    if cmds.undoInfo(
                        q=True, undoName=True
                    ) == chunk:
                        cmds.undo()

                    fn, pts, restored = read_mesh()

                    actual = Counter(
                        canonical(
                            [key(pts[v]) for v in loop]
                        )
                        for loop in restored
                    )

                    if actual != before:
                        self.warning(
                            "Geometry not restored. "
                            "Undo or reopen saved scene."
                        )
                except Exception:
                    pass

            self.warning(
                "Bridge V6 failed: " + str(error)
            )
            return

        print("[Bridge V6] Completed pairs:", len(pairs))
        print("[Bridge V6] Topology validation passed.")

        self.info(
            "Bridge V6: {} pairs completed".format(
                len(pairs)
            )
        )


    # ----------------------------
    # EDGES TO CURVE
    # ----------------------------


    def edges_to_curve(self, *args):

        edges = self.selected_edges()

        if not edges:
            self.warning(
                "Select connected polygon edges."
            )
            return

        try:

            self.edge_mesh(edges)

            cmds.select(
                edges,
                replace=True
            )

            # Maya reads the active edge selection.
            # Do not pass the edge list as an argument.

            result = cmds.polyToCurve(
                form=0,
                degree=1,
                constructionHistory=False
            )

            if not result:
                raise RuntimeError(
                    "Curve creation failed."
                )

            curve = result[0]

            # Clean construction history.

            cmds.delete(
                curve,
                constructionHistory=True
            )

            # Center pivot without changing curve shape.

            cmds.xform(
                curve,
                centerPivots=True
            )

            # Rename for organized scene hierarchy.

            curve = cmds.rename(
                curve,
                "ME_Path_CRV#"
            )

            cmds.select(
                curve,
                replace=True
            )

            self.info(
                "Clean NURBS curve created"
            )

        except Exception as exc:

            self.warning(
                "Edge to Curve failed: " + str(exc)
            )

    # ----------------------------
    # UI
    # ----------------------------

    def make_button(
        self, label, command, color, annotation
    ):
        return cmds.button(
            label=label,
            height=32,
            backgroundColor=color,
            enableBackground=True,
            annotation=annotation,
            command=command
        )

    def duplicate_faces(self, *args):
        import re

        selection = cmds.ls(
            selection=True,
            flatten=True,
            long=True
        ) or []

        faces = [
            x for x in selection if ".f[" in x
        ]

        if not faces:
            self.warning(
                "Duplicate Face: Select polygon faces."
            )
            return

        meshes = {
            x.split(".f[")[0] for x in faces
        }

        if len(meshes) != 1:
            self.warning(
                "Select faces from one mesh."
            )
            return

        mesh = next(iter(meshes))

        try:
            selected_ids = set()

            for face in faces:
                match = re.search(
                    r"\.f\[(\d+)\]$",
                    face
                )

                if not match:
                    raise ValueError(
                        "Invalid face selection."
                    )

                selected_ids.add(
                    int(match.group(1))
                )

            face_count = cmds.polyEvaluate(
                mesh, face=True
            )

            if not selected_ids:
                return

            if max(selected_ids) >= face_count:
                raise ValueError(
                    "Face index is out of range."
                )

        except Exception as exc:
            self.warning(str(exc))
            return

        opened = False
        error = None
        new_mesh = None

        try:
            cmds.undoInfo(openChunk=True)
            opened = True

            # Duplicate the complete source mesh.
            # The original remains untouched.
            new_mesh = cmds.duplicate(
                mesh,
                returnRootsOnly=True
            )[0]

            # Remove every face not selected.
            unwanted = sorted(
                set(range(face_count)) - selected_ids
            )

            # Group consecutive indices for speed.
            ranges = []

            if unwanted:
                start = previous = unwanted[0]

                for index in unwanted[1:]:
                    if index == previous + 1:
                        previous = index
                    else:
                        ranges.append(
                            (start, previous)
                        )
                        start = previous = index

                ranges.append(
                    (start, previous)
                )

            components = []

            for start, end in ranges:
                if start == end:
                    suffix = ".f[{}]".format(start)
                else:
                    suffix = ".f[{}:{}]".format(
                        start, end
                    )

                components.append(
                    new_mesh + suffix
                )

            if components:
                cmds.polyDelFacet(
                    components,
                    constructionHistory=False
                )

            # Clean history on the new mesh.
            cmds.delete(
                new_mesh,
                constructionHistory=True
            )

            # Center pivot without moving geometry.
            cmds.xform(
                new_mesh,
                centerPivots=True
            )

            new_mesh = cmds.rename(
                new_mesh,
                "ME_DuplicateFace#"
            )

            cmds.select(
                new_mesh,
                replace=True
            )

        except Exception as exc:
            error = exc

        finally:
            if opened:
                cmds.undoInfo(closeChunk=True)

        if error is not None:
            try:
                cmds.undo()
            except Exception:
                pass

            self.warning(
                "Duplicate Face: " + str(error)
            )
        else:
            self.info(
                "Duplicate Face created"
            )

    def create_box(self, *args):
        import maya.cmds as cmds
        import maya.mel as mel
        import maya.utils

        # ------------------------------------
        # CLEAN PREVIOUS BOX WATCHERS
        # ------------------------------------

        def kill_jobs():
            jobs = getattr(self, "_me_box_jobs", [])
            self._me_box_jobs = []

            for job in jobs:
                try:
                    if cmds.scriptJob(exists=job):
                        cmds.scriptJob(
                            kill=job,
                            force=True
                        )
                except Exception:
                    pass

        kill_jobs()

        # ------------------------------------
        # FIND VISIBLE POLYGON MESHES
        # ------------------------------------

        def is_visible(path):
            parts = path.split("|")
            current = ""

            for part in parts:
                if not part:
                    continue

                current += "|" + part

                if not cmds.objExists(current):
                    return False

                try:
                    if cmds.attributeQuery(
                        "visibility",
                        node=current,
                        exists=True
                    ):
                        if not cmds.getAttr(
                            current + ".visibility"
                        ):
                            return False

                    if cmds.attributeQuery(
                        "overrideEnabled",
                        node=current,
                        exists=True
                    ):
                        enabled = cmds.getAttr(
                            current + ".overrideEnabled"
                        )

                        if enabled and not cmds.getAttr(
                            current + ".overrideVisibility"
                        ):
                            return False

                except Exception:
                    return False

            return True

        shapes = cmds.ls(
            type="mesh",
            long=True,
            noIntermediate=True
        ) or []

        targets = []
        seen = set()

        for shape in shapes:
            parents = cmds.listRelatives(
                shape,
                parent=True,
                fullPath=True
            ) or []

            if not parents:
                continue

            obj = parents[0]

            if obj in seen:
                continue

            if not is_visible(shape):
                continue

            seen.add(obj)
            targets.append(obj)

        if not targets:
            self.warning(
                "BOX: No visible polygon surfaces."
            )
            return

        # Protect large Maya scenes from
        # excessive live-surface activation.
        MAX_LIVE_OBJECTS = 300

        if len(targets) > MAX_LIVE_OBJECTS:
            self.warning(
                "BOX: Too many visible meshes ({}). "
                "Temporarily hide unrelated objects "
                "and try again.".format(len(targets))
            )
            return

        # ------------------------------------
        # REMEMBER EXISTING OBJECTS
        # ------------------------------------

        existing = set(
            cmds.ls(
                type="transform",
                uuid=True
            ) or []
        )

        # ------------------------------------
        # CLEANUP AFTER CREATION
        # ------------------------------------

        def cleanup():
            kill_jobs()

            try:
                cmds.makeLive(none=True)
            except Exception:
                pass

        def get_new_selected_box():
            selection = cmds.ls(
                selection=True,
                objectsOnly=True,
                long=True
            ) or []

            for obj in selection:
                if not cmds.objExists(obj):
                    continue

                uuids = cmds.ls(
                    obj,
                    uuid=True
                ) or []

                if not uuids:
                    continue

                if uuids[0] in existing:
                    continue

                shapes = cmds.listRelatives(
                    obj,
                    shapes=True,
                    noIntermediate=True,
                    fullPath=True
                ) or []

                if any(
                    cmds.nodeType(s) == "mesh"
                    for s in shapes
                ):
                    return obj

            return None

        # ------------------------------------
        # START NATIVE INTERACTIVE BOX
        # ------------------------------------

        try:
            # Clear old live surfaces.
            cmds.makeLive(none=True)

            # Make visible scene geometry live.
            cmds.makeLive(*targets)

            # Remove selection requirement.
            cmds.select(clear=True)

            # Enable Maya's native component
            # preselection highlighting.
            try:
                cmds.selectPref(
                    preSelectHilite=True,
                    preSelectClosest=True
                )
            except Exception:
                pass

            # Original stable interactive cube.
            mel.eval(
                "setToolTo CreatePolyCubeCtx;"
            )

            creation_context = cmds.currentCtx()

            # --------------------------------
            # DETECT TOOL COMPLETION / EXIT
            # --------------------------------

            def check_tool_finished():
                try:
                    current = cmds.currentCtx()

                    if current == creation_context:
                        return

                    new_box = get_new_selected_box()

                    cleanup()

                    if new_box:
                        cmds.select(
                            new_box,
                            replace=True
                        )

                        self.info(
                            "BOX completed - Make Live OFF"
                        )

                except Exception:
                    cleanup()

            def tool_changed():
                maya.utils.executeDeferred(
                    check_tool_finished
                )

            # Watch only during this box session.
            job = cmds.scriptJob(
                event=[
                    "ToolChanged",
                    tool_changed
                ],
                protected=False
            )

            self._me_box_jobs = [job]

            self.info(
                "BOX ready | Surface Snap | V: Vertex"
            )

        except Exception as exc:
            cleanup()

            self.warning(
                "BOX failed: " + str(exc)
            )

    def smart_extrude(self, *args):
        import maya.cmds as cmds
        import maya.mel as mel

        faces = cmds.filterExpand(
            selectionMask=34,
            expand=True
        ) or []

        if not faces:
            self.warning("Select polygon faces first.")
            return

        try:

            # Find Maya's native interactive
            # Smart Extrude runtime command.

            names = [
                "SmartExtrude",
                "PolySmartExtrude",
                "SmartExtrudeTool"
            ]

            defaults = cmds.runTimeCommand(
                query=True,
                defaultCommandArray=True
            ) or []

            for name in defaults:

                label = cmds.runTimeCommand(
                    name, q=True, label=True
                ) or ""

                if label.strip().lower() == "smart extrude":
                    names.append(name)

            for name in dict.fromkeys(names):

                if cmds.runTimeCommand(
                    name, exists=True
                ):
                    mel.eval(name + ";")
                    self.info("Smart Extrude active")
                    return

            self.warning(
                "Native command not found. "
                "Use Edit Mesh > Smart Extrude."
            )

        except Exception as exc:
            self.warning(
                "Smart Extrude: " + str(exc)
            )

    def mesh_check(self, *args):
        import maya.cmds as cmds
        import maya.api.OpenMaya as om
        from collections import Counter

        objects = cmds.ls(
            sl=True,
            objectsOnly=True,
            long=True
        ) or []

        if not objects:
            self.warning("Select mesh objects first.")
            return

        shapes = []

        for obj in objects:

            if cmds.nodeType(obj) == "mesh":
                shapes.append(obj)
            else:
                shapes.extend(
                    cmds.listRelatives(
                        obj,
                        shapes=True,
                        noIntermediate=True,
                        fullPath=True,
                        type="mesh"
                    ) or []
                )

        shapes = list(dict.fromkeys(shapes))

        if not shapes:
            self.warning("No polygon mesh selected.")
            return

        report = []

        for shape in shapes:

            sl = om.MSelectionList()
            sl.add(shape)
            dag = sl.getDagPath(0)

            fn = om.MFnMesh(dag)
            pts = fn.getPoints(om.MSpace.kWorld)

            border = 0
            nonmanifold = 0
            zero_edges = 0

            it = om.MItMeshEdge(dag)

            while not it.isDone():

                if it.onBoundary():
                    border += 1

                if len(it.getConnectedFaces()) > 2:
                    nonmanifold += 1

                if (
                    pts[it.vertexId(0)] -
                    pts[it.vertexId(1)]
                ).length() < 0.000001:
                    zero_edges += 1

                it.next()

            zero_faces = 0
            signatures = Counter()

            it = om.MItMeshPolygon(dag)

            while not it.isDone():

                if it.getArea(
                    om.MSpace.kWorld
                ) < 0.00000001:
                    zero_faces += 1

                keys = []

                for vid in it.getVertices():

                    p = pts[vid]

                    keys.append((
                        round(p.x, 6),
                        round(p.y, 6),
                        round(p.z, 6)
                    ))

                signatures[tuple(sorted(keys))] += 1

                it.next()

            overlap = sum(
                count - 1
                for count in signatures.values()
                if count > 1
            )

            lamina = cmds.polyInfo(
                shape, laminaFaces=True
            ) or []

            nm_vertices = cmds.polyInfo(
                shape, nonManifoldVertices=True
            ) or []

            report.extend([
                shape.split("|")[-1],
                "Faces: {}".format(fn.numPolygons),
                "Open borders: {}".format(border),
                "Non-manifold edges: {}".format(
                    nonmanifold
                ),
                "Non-manifold vertex reports: {}".format(
                    len(nm_vertices)
                ),
                "Lamina reports: {}".format(len(lamina)),
                "Coincident faces: {}".format(overlap),
                "Zero area faces: {}".format(zero_faces),
                "Zero length edges: {}".format(zero_edges),
                ""
            ])

        message = chr(10).join(report)

        print(message)

        cmds.confirmDialog(
            title="ME Mesh Check",
            message=message,
            button=["OK"]
        )

    def uv_editor(self, *args):
        import maya.mel as mel
        try:
            mel.eval("TextureViewWindow;")
        except Exception as exc:
            self.warning("UV Editor: " + str(exc))




    def _me_uv_action_original(self, action, *args):
        import maya.mel as mel

        selection = cmds.ls(
            sl=True, long=True
        ) or []

        if not selection:
            self.warning("Select UVs or mesh components.")
            return

        try:

            # CUT AND SEW

            if action in ("cut", "sew"):

                edges = cmds.filterExpand(
                    selectionMask=32,
                    expand=True
                ) or []

                if not edges:
                    self.warning("Select polygon edges.")
                    return

                if action == "cut":
                    cmds.polyMapCut(
                        edges,
                        constructionHistory=True
                    )
                else:
                    cmds.polyMapSewMove(
                        edges,
                        constructionHistory=True
                    )

                return

            # TEXEL DENSITY

            if action in ("density_get", "density_set"):

                mel.eval("TextureViewWindow;")

                commands = {
                    "density_get":
                        "uvTkDoGetTexelDensity;",
                    "density_set":
                        "uvTkDoSetTexelDensity;"
                }

                mel.eval(commands[action])
                return

            # OPERATIONS THAT CHANGE UV PLACEMENT

            if action in ("layout", "stack"):

                message = (
                    "Pack selected shells into 0-1 space?"
                    if action == "layout"
                    else "Create intentional UV overlap?"
                )

                answer = cmds.confirmDialog(
                    title="Precision UV Tools",
                    message=message,
                    button=["Continue", "Cancel"],
                    defaultButton="Continue",
                    cancelButton="Cancel",
                    dismissString="Cancel"
                )

                if answer != "Continue":
                    return

            uvs = cmds.polyListComponentConversion(
                selection, toUV=True
            ) or []

            if not uvs:
                self.warning("No UVs found.")
                return

            cmds.select(uvs, replace=True)

            if action == "unfold":

                cmds.u3dUnfold(
                    ite=1,
                    p=0,
                    bi=1,
                    tf=1,
                    ms=128,
                    rs=0
                )

            elif action == "straighten":

                mel.eval(
                    'texStraightenUVs "UV" 30;'
                )

            elif action == "orient":

                mel.eval("texOrientShells;")

            elif action == "stack":

                mel.eval("texStackShells {};")

            elif action == "layout":

                cmds.u3dLayout(
                    res=1024,
                    spc=0.004,
                    mar=0.004,
                    scl=0,
                    rst=90
                )

            self.info(
                "UV " + action.upper() + " completed"
            )

        except Exception as exc:
            self.warning(
                "UV " + action + ": " + str(exc)
            )

    def me_uv_panel(self):
        import maya.cmds as cmds

        for panel in cmds.getPanel(
            scriptType="polyTexturePlacementPanel"
        ) or []:

            if cmds.textureWindow(panel, exists=True):
                return panel

        raise RuntimeError(
            "Open UV Editor once to initialize Maya UV tools."
        )


    def me_checker_grid_size(self):

        import maya.cmds as cmds

        key = "ME_CheckerGridSize"

        value = (
            cmds.optionVar(q=key)
            if cmds.optionVar(exists=key)
            else 64
        )

        return value if value in (
            8, 16, 32, 64, 128
        ) else 64

    def me_checker_image(self, cells=None):

        import os
        import maya.cmds as cmds

        if cells is None:
            cells = self.me_checker_grid_size()

        cells = int(cells)

        if cells not in (8, 16, 32, 64, 128):
            raise RuntimeError("Invalid checker size.")

        show_labels = cells <= 16

        size = 2048
        cell_size = size // cells

        folder = os.path.join(
            cmds.internalVar(userPrefDir=True),
            "ME_UV_Textures"
        )

        os.makedirs(folder, exist_ok=True)

        filename = os.path.join(
            folder,
            "ME_A1_Checker_V6_{}.png".format(cells)
        )

        if os.path.isfile(filename):
            return filename.replace(chr(92), "/")

        image = QtGui.QImage(
            size,
            size,
            QtGui.QImage.Format.Format_RGB32
        )

        image.fill(QtGui.QColor("#568B7D"))

        painter = QtGui.QPainter(image)

        try:

            palette = [
                "#568B7D",
                "#F0E294",
                "#F2AA70",
                "#D76456"
            ]

            font = QtGui.QFont("Arial")
            font.setPixelSize(
                int(cell_size * 0.43)
            )

            painter.setFont(font)

            painter.setRenderHint(
                QtGui.QPainter.RenderHint.TextAntialiasing,
                True
            )

            for row in range(cells):

                for col in range(cells):

                    x = col * cell_size
                    y = row * cell_size

                    color = QtGui.QColor(
                        palette[(col-row) % 4]
                    )

                    painter.fillRect(
                        x,
                        y,
                        cell_size,
                        cell_size,
                        color
                    )

                    if show_labels:

                        label = "{}{}".format(
                            chr(65 + row),
                            col + 1
                        )

                        painter.setPen(
                            QtGui.QColor("#202524")
                        )

                        painter.drawText(
                            QtCore.QRect(
                                x,
                                y,
                                cell_size,
                                cell_size
                            ),
                            QtCore.Qt.AlignmentFlag.AlignCenter,
                            label
                        )

        finally:
            painter.end()

        if not image.save(filename, "PNG"):
            raise RuntimeError("Checker image save failed.")

        return filename.replace(chr(92), "/")

    def me_change_checker_grid(self, value, *args):

        import json
        import maya.cmds as cmds

        try:

            cells = int(value)

            if cells not in (8, 16, 32, 64, 128):
                raise RuntimeError("Invalid grid size.")

            groups = [
                sg for sg in cmds.ls(
                    type="shadingEngine"
                ) or []
                if cmds.attributeQuery(
                    "meCheckerSnapshotV3",
                    node=sg,
                    exists=True
                )
            ]

            if len(groups) > 1:
                raise RuntimeError(
                    "Multiple checker previews found."
                )

            if groups:

                snapshot = json.loads(
                    cmds.getAttr(
                        groups[0]
                        + ".meCheckerSnapshotV3"
                    )
                )

                textures = []

                for uid in snapshot["nodes"]:

                    for node in cmds.ls(uid) or []:

                        if cmds.nodeType(node) == "file":
                            textures.append(node)

                if len(textures) != 1:
                    raise RuntimeError(
                        "Checker texture not found."
                    )

                cmds.setAttr(
                    textures[0] + ".fileTextureName",
                    self.me_checker_image(cells),
                    type="string"
                )

            cmds.optionVar(
                intValue=(
                    "ME_CheckerGridSize",
                    cells
                )
            )

            cmds.refresh()

            print(
                "[ME Checker] {} x {}".format(
                    cells, cells
                )
            )

        except Exception as exc:
            cmds.warning(
                "Checker Settings: " + str(exc)
            )

    def me_checker(self, *args):

        import json
        import hashlib
        import maya.cmds as cmds
        import maya.api.OpenMaya as om
        from collections import defaultdict

        # Checker density: adjustable in source.
        REPEAT = 1

        resolution = int(
            getattr(self, "_me_td_resolution", 2048)
        )

        PIXELS_PER_CELL = 128

        def generate_checker():
            return self.me_checker_image()

        TAG = "meCheckerSnapshotV3"

        def mesh_api(shape):

            sl = om.MSelectionList()
            sl.add(shape)
            dag = sl.getDagPath(0)

            if dag.isInstanced():
                raise RuntimeError(
                    "Instanced meshes are not supported."
                )

            return dag, om.MFnMesh(dag)

        def uuid(node):
            return cmds.ls(node, uuid=True)[0]

        def resolve(uid):
            return (cmds.ls(uid, long=True) or [None])[0]

        def topology(fn):

            counts, vertices = fn.getVertices()

            data = repr((
                list(counts),
                list(vertices)
            )).encode("utf-8")

            return hashlib.sha256(data).hexdigest()

        def get_assignments(dag, fn):

            shaders, indices = fn.getConnectedShaders(
                dag.instanceNumber()
            )

            groups = [
                om.MFnDependencyNode(node).name()
                for node in shaders
            ]

            result = defaultdict(list)

            for fid, index in enumerate(indices):

                if index < 0 or index >= len(groups):
                    raise RuntimeError(
                        "Mesh contains unassigned faces."
                    )

                result[uuid(groups[index])].append(fid)

            return dict(result)

        def face_ranges(shape, ids):

            ids = sorted(ids)

            if not ids:
                return []

            result = []
            start = last = ids[0]

            for fid in ids[1:]:

                if fid == last + 1:
                    last = fid
                    continue

                result.append(
                    "{}.f[{}:{}]".format(
                        shape, start, last
                    )
                )

                start = last = fid

            result.append(
                "{}.f[{}:{}]".format(
                    shape, start, last
                )
            )

            return result

        def transaction(name, callback):

            if not cmds.undoInfo(q=True, state=True):
                raise RuntimeError("Enable Maya Undo first.")

            cmds.undoInfo(
                openChunk=True,
                chunkName=name
            )

            try:
                callback()

            except Exception:

                cmds.undoInfo(closeChunk=True)

                if cmds.undoInfo(
                    q=True, undoName=True
                ) == name:
                    cmds.undo()

                raise

            else:
                cmds.undoInfo(closeChunk=True)

        try:

            existing = [
                sg
                for sg in cmds.ls(
                    type="shadingEngine"
                ) or []
                if cmds.attributeQuery(
                    TAG, node=sg, exists=True
                )
            ]

            if len(existing) > 1:
                raise RuntimeError(
                    "Multiple checker previews found."
                )

            # =====================================
            # CHECKER OFF - RESTORE MATERIALS
            # =====================================

            if existing:

                sg = existing[0]

                snapshot = json.loads(
                    cmds.getAttr(sg + "." + TAG)
                )

                restore = []

                # Validate before changing anything.

                for record in snapshot["meshes"]:

                    shape = resolve(record["uuid"])

                    if not shape:
                        continue

                    dag, fn = mesh_api(shape)

                    if topology(fn) != record["topology"]:
                        raise RuntimeError(
                            "Mesh topology changed. "
                            "Undo topology edits first."
                        )

                    for group_id, ids in (
                        record["assignments"].items()
                    ):

                        group = resolve(group_id)

                        if not group:
                            raise RuntimeError(
                                "Original material group missing."
                            )

                        restore.append((
                            shape,
                            group,
                            ids,
                            fn.numPolygons
                        ))

                def disable():

                    for shape, group, ids, count in restore:

                        if len(ids) == count:

                            cmds.sets(
                                shape,
                                edit=True,
                                forceElement=group
                            )

                        else:

                            cmds.sets(
                                face_ranges(shape, ids),
                                edit=True,
                                forceElement=group
                            )

                    # Verify original face assignments.

                    for record in snapshot["meshes"]:

                        shape = resolve(record["uuid"])

                        if not shape:
                            continue

                        dag, fn = mesh_api(shape)

                        if get_assignments(
                            dag, fn
                        ) != record["assignments"]:

                            raise RuntimeError(
                                "Material restoration mismatch."
                            )

                    # Do not delete a checker that is
                    # still assigned to another object.

                    if cmds.sets(sg, q=True):
                        raise RuntimeError(
                            "Checker still assigned to "
                            "another mesh."
                        )

                    nodes = [
                        resolve(uid)
                        for uid in snapshot["nodes"]
                    ]

                    nodes = [
                        n for n in nodes if n
                    ]

                    if nodes:
                        cmds.delete(nodes)

                transaction(
                    "ME Checker OFF",
                    disable
                )

                cmds.refresh()

                print(
                    "[ME Checker] OFF - Materials restored"
                )

                return

            # =====================================
            # CHECKER ON - FIND SELECTED MESHES
            # =====================================

            selection = cmds.ls(
                sl=True,
                objectsOnly=True,
                long=True
            ) or []

            shapes = []

            for obj in selection:

                if cmds.nodeType(obj) == "mesh":
                    shapes.append(obj)

                else:

                    shapes.extend(
                        cmds.listRelatives(
                            obj,
                            shapes=True,
                            noIntermediate=True,
                            fullPath=True,
                            type="mesh"
                        ) or []
                    )

            shapes = list(dict.fromkeys(shapes))

            if not shapes:
                raise RuntimeError(
                    "Select polygon mesh objects first."
                )

            records = []

            for shape in shapes:

                if cmds.referenceQuery(
                    shape, isNodeReferenced=True
                ):
                    raise RuntimeError(
                        "Referenced meshes are not supported."
                    )

                dag, fn = mesh_api(shape)

                if fn.numPolygons == 0:
                    continue

                records.append({
                    "uuid": uuid(shape),
                    "topology": topology(fn),
                    "assignments": get_assignments(
                        dag, fn
                    )
                })

            if not records:
                raise RuntimeError(
                    "No valid polygon meshes."
                )

            # =====================================
            # CREATE TEMPORARY CHECKER SHADER
            # =====================================

            def enable():

                shader = cmds.shadingNode(
                    "lambert",
                    asShader=True,
                    name="ME_UV_Checker_MAT"
                )

                texture = cmds.shadingNode(
                    "file",
                    asTexture=True,
                    name="ME_UV_Checker_TEX"
                )

                cmds.setAttr(
                    texture + ".fileTextureName",
                    generate_checker(),
                    type="string"
                )

                place = cmds.shadingNode(
                    "place2dTexture",
                    asUtility=True,
                    name="ME_UV_Checker_UV"
                )

                sg = cmds.sets(
                    renderable=True,
                    noSurfaceShader=True,
                    empty=True,
                    name="ME_UV_Checker_SG"
                )

                cmds.connectAttr(
                    place + ".outUV",
                    texture + ".uvCoord",
                    force=True
                )

                cmds.connectAttr(
                    place + ".outUvFilterSize",
                    texture + ".uvFilterSize",
                    force=True
                )

                cmds.connectAttr(
                    texture + ".outColor",
                    shader + ".color",
                    force=True
                )

                cmds.connectAttr(
                    shader + ".outColor",
                    sg + ".surfaceShader",
                    force=True
                )



                cmds.setAttr(
                    place + ".repeatU",
                    REPEAT
                )

                cmds.setAttr(
                    place + ".repeatV",
                    REPEAT
                )

                # Store restoration data inside
                # the scene rather than RAM only.

                snapshot = {
                    "meshes": records,
                    "nodes": [
                        uuid(n) for n in [
                            shader, texture, place, sg
                        ]
                    ]
                }

                cmds.addAttr(
                    sg,
                    longName=TAG,
                    dataType="string"
                )

                cmds.setAttr(
                    sg + "." + TAG,
                    json.dumps(snapshot),
                    type="string"
                )

                for record in records:

                    shape = resolve(record["uuid"])

                    cmds.sets(
                        shape,
                        edit=True,
                        forceElement=sg
                    )

                    dag, fn = mesh_api(shape)

                    expected = {
                        uuid(sg): list(
                            range(fn.numPolygons)
                        )
                    }

                    if get_assignments(
                        dag, fn
                    ) != expected:

                        raise RuntimeError(
                            "Checker assignment failed."
                        )

            transaction(
                "ME Checker ON",
                enable
            )

            # Enable textured viewport display.

            for panel in cmds.getPanel(
                type="modelPanel"
            ) or []:

                try:

                    cmds.modelEditor(
                        panel,
                        edit=True,
                        displayTextures=True,
                        useDefaultMaterial=False
                    )

                except Exception:
                    pass

            cmds.refresh()

            print(
                "[ME Checker] ON - Press again to restore"
            )

        except Exception as exc:

            self.warning(
                "Checker Map: " + str(exc)
            )



    def me_uv_distortion(self, *args):
        import maya.cmds as cmds

        try:
            panel = self.me_uv_panel()

            state = not cmds.textureWindow(
                panel, q=True, displayDistortion=True
            )

            if state:
                cmds.textureWindow(
                    panel, e=True,
                    displayCheckered=False
                )

            cmds.textureWindow(
                panel, e=True,
                displayDistortion=state,
                viewPortImage=True
            )

            cmds.refresh()

            print(
                "[UV Distortion]",
                "ON" if state else "OFF"
            )

        except Exception as exc:
            self.warning(str(exc))


    def me_density(self, action):

        import math
        import uuid
        import maya.cmds as cmds
        import maya.api.OpenMaya as om
        from collections import defaultdict

        try:

            resolution = int(
                cmds.optionMenu(
                    self._me_td_res_ui,
                    q=True,
                    value=True
                )
            )

            target = float(
                cmds.floatField(
                    self._me_td_value_ui,
                    q=True,
                    value=True
                )
            )

            if resolution <= 0:
                raise RuntimeError(
                    "Invalid texture resolution."
                )

            if action == "density_set":

                if not math.isfinite(target) or target <= 0:
                    raise RuntimeError(
                        "Density must be greater than zero."
                    )

            def report(message):

                cmds.text(
                    self._me_td_status_ui,
                    e=True,
                    label=message
                )

                print("[ME Texel Density]", message)

            # -------------------------------------
            # COLLECT SELECTED UV COMPONENTS
            # -------------------------------------

            selection = cmds.ls(
                sl=True, long=True
            ) or []

            if not selection:
                raise RuntimeError(
                    "Select polygon objects or UVs."
                )

            converted = cmds.polyListComponentConversion(
                selection,
                toUV=True
            ) or []

            expanded = cmds.ls(
                converted,
                flatten=True,
                long=True
            ) or []

            grouped = defaultdict(set)

            for item in expanded:

                if ".map[" not in item:
                    continue

                obj, index = item.rsplit(".map[", 1)

                sl = om.MSelectionList()
                sl.add(obj)

                dag = sl.getDagPath(0)

                if dag.node().hasFn(om.MFn.kTransform):

                    shapes = cmds.listRelatives(
                        obj,
                        shapes=True,
                        noIntermediate=True,
                        fullPath=True,
                        type="mesh"
                    ) or []

                    if len(shapes) != 1:
                        raise RuntimeError(
                            "Expected one mesh shape."
                        )

                    shape = shapes[0]

                else:
                    shape = dag.fullPathName()

                grouped[shape].add(
                    int(index[:-1])
                )

            if not grouped:
                raise RuntimeError(
                    "No valid UVs selected."
                )

            # -------------------------------------
            # MESH HELPERS
            # -------------------------------------

            def mesh_api(shape):

                sl = om.MSelectionList()
                sl.add(shape)

                dag = sl.getDagPath(0)

                if dag.isInstanced():
                    raise RuntimeError(
                        "Instanced meshes are not supported."
                    )

                return dag, om.MFnMesh(dag)

            def calculate_density(world_area, uv_area):

                if world_area <= 1e-12:
                    raise RuntimeError(
                        "Zero world area."
                    )

                if uv_area <= 1e-12:
                    raise RuntimeError(
                        "Zero UV area."
                    )

                # Maya API uses internal centimeters.
                # Density is calculated in px/cm.

                return (
                    1.0
                    * resolution
                    * math.sqrt(uv_area / world_area)
                )

            def uv_components(shape, ids):

                ids = sorted(set(ids))

                result = []
                start = last = ids[0]

                for index in ids[1:]:

                    if index == last + 1:
                        last = index
                        continue

                    result.append(
                        "{}.map[{}:{}]".format(
                            shape, start, last
                        )
                    )

                    start = last = index

                result.append(
                    "{}.map[{}:{}]".format(
                        shape, start, last
                    )
                )

                return result

            # -------------------------------------
            # MEASURE COMPLETE UV SHELLS
            # -------------------------------------

            records = []

            for shape, selected_ids in grouped.items():

                dag, fn = mesh_api(shape)

                uv_set = fn.currentUVSetName()

                if not uv_set:
                    raise RuntimeError("No active UV set.")

                u, v = fn.getUVs(uv_set)

                shell_count, shell_ids = (
                    fn.getUvShellsIds(uv_set)
                )

                selected_shells = {
                    shell_ids[i]
                    for i in selected_ids
                    if 0 <= i < len(shell_ids)
                    and shell_ids[i] >= 0
                }

                members = defaultdict(list)

                for index, sid in enumerate(shell_ids):

                    if sid in selected_shells:
                        members[sid].append(index)

                counts, indices = fn.getAssignedUVs(
                    uv_set
                )

                world_areas = defaultdict(float)
                uv_areas = defaultdict(float)
                face_ids = defaultdict(list)

                it = om.MItMeshPolygon(dag)
                offset = 0

                while not it.isDone():

                    fid = it.index()
                    count = counts[fid]

                    ids = list(
                        indices[offset:offset + count]
                    )

                    offset += count

                    if len(ids) >= 3:

                        if any(
                            i < 0 or i >= len(shell_ids)
                            for i in ids
                        ):
                            raise RuntimeError(
                                "Invalid UV index. Run UV Check."
                            )

                        sids = {
                            shell_ids[i] for i in ids
                        }

                        if sids & selected_shells:

                            if (
                                len(sids) != 1
                                or count
                                != it.polygonVertexCount()
                            ):
                                raise RuntimeError(
                                    "Invalid UV shell."
                                )

                            sid = next(iter(sids))

                            aw = it.getArea(
                                om.MSpace.kWorld
                            )

                            au = abs(
                                it.getUVArea(uv_set)
                            )

                            if (
                                not math.isfinite(aw)
                                or not math.isfinite(au)
                                or aw <= 1e-12
                                or au <= 1e-12
                            ):
                                raise RuntimeError(
                                    "Degenerate face detected. "
                                    "Run UV Check first."
                                )

                            world_areas[sid] += aw
                            uv_areas[sid] += au
                            face_ids[sid].append(fid)

                    it.next()

                for sid, ids in members.items():

                    aw = world_areas[sid]
                    au = uv_areas[sid]

                    current = calculate_density(aw, au)

                    # Preserve shell center.

                    pivot_u = sum(
                        u[i] for i in ids
                    ) / len(ids)

                    pivot_v = sum(
                        v[i] for i in ids
                    ) / len(ids)

                    records.append({
                        "shape": shape,
                        "uv_set": uv_set,
                        "faces": face_ids[sid],
                        "components": uv_components(
                            shape, ids
                        ),
                        "world_area": aw,
                        "uv_area": au,
                        "current": current,
                        "pivot_u": pivot_u,
                        "pivot_v": pivot_v
                    })

            if not records:
                raise RuntimeError(
                    "No measurable UV shells."
                )

            # -------------------------------------
            # GET TEXEL DENSITY
            # -------------------------------------

            if action == "density_get":

                world_area = sum(
                    r["world_area"] for r in records
                )

                uv_area = sum(
                    r["uv_area"] for r in records
                )

                measured = calculate_density(
                    world_area,
                    uv_area
                )

                cmds.floatField(
                    self._me_td_value_ui,
                    e=True,
                    value=measured
                )

                report(
                    'GET: {:.2f} px/cm'.format(measured)
                )

                print(
                    "Shells:", len(records)
                )

                print(
                    'Min: {:.2f} | Max: {:.2f} px/cm'.format(
                        min(r["current"] for r in records),
                        max(r["current"] for r in records)
                    )
                )

                return

            if action != "density_set":
                raise RuntimeError("Unknown density action.")

            # -------------------------------------
            # PLAN UV SCALE FACTORS
            # -------------------------------------

            for record in records:

                factor = (
                    target / record["current"]
                )

                if not math.isfinite(factor) or factor <= 0:
                    raise RuntimeError(
                        "Invalid UV scale factor."
                    )

                record["factor"] = factor

            if not cmds.undoInfo(q=True, state=True):
                raise RuntimeError(
                    "Enable Maya Undo first."
                )

            # -------------------------------------
            # SET TEXEL DENSITY
            # -------------------------------------

            chunk = (
                "ME Texel Density "
                + uuid.uuid4().hex[:8]
            )

            cmds.undoInfo(
                openChunk=True,
                chunkName=chunk
            )

            error = None
            measured_values = []

            try:

                for record in records:

                    factor = record["factor"]

                    if math.isclose(
                        factor, 1.0,
                        rel_tol=0.000001
                    ):
                        continue

                    result = cmds.polyEditUV(
                        record["components"],
                        uvSetName=record["uv_set"],
                        relative=True,
                        scale=True,
                        scaleU=factor,
                        scaleV=factor,
                        pivotU=record["pivot_u"],
                        pivotV=record["pivot_v"]
                    )

                    if result is False:
                        raise RuntimeError(
                            "Maya UV scaling failed."
                        )

                # ---------------------------------
                # VERIFY ACTUAL UV DENSITY
                # ---------------------------------

                for record in records:

                    dag, fn = mesh_api(
                        record["shape"]
                    )

                    it = om.MItMeshPolygon(dag)

                    new_world_area = 0.0
                    new_uv_area = 0.0

                    for fid in record["faces"]:

                        it.setIndex(fid)

                        new_world_area += it.getArea(
                            om.MSpace.kWorld
                        )

                        new_uv_area += abs(
                            it.getUVArea(
                                record["uv_set"]
                            )
                        )

                    actual = calculate_density(
                        new_world_area,
                        new_uv_area
                    )

                    measured_values.append(actual)

                    # 0.5 percent tolerance.

                    if not math.isclose(
                        actual,
                        target,
                        rel_tol=0.005,
                        abs_tol=0.01
                    ):

                        raise RuntimeError(
                            "Verification failed. "
                            "Target: {:.3f}, Actual: {:.3f}"
                            .format(target, actual)
                        )

            except Exception as exc:
                error = exc

            finally:
                cmds.undoInfo(closeChunk=True)

            if error is not None:

                if cmds.undoInfo(
                    q=True, undoName=True
                ) == chunk:

                    cmds.undo()

                else:

                    cmds.warning(
                        "Automatic rollback not confirmed. "
                        "Check current UVs before continuing."
                    )

                raise error

            report(
                'SET: {:.2f} px/cm - Verified'.format(
                    target
                )
            )

            print(
                "[ME Texel Density] Verified shells:",
                len(measured_values)
            )

            print(
                "[ME Texel Density] Actual min/max:",
                min(measured_values),
                max(measured_values)
            )

            cmds.refresh()

        except Exception as exc:

            cmds.warning(
                "Texel Density: " + str(exc)
            )



    def me_uv_action(self, action, *args):

        if action in ("density_get", "density_set"):
            return self.me_density(action)

        return self._me_uv_action_original(
            action, *args
        )


    def uv_check(self, *args):

        import math
        import maya.api.OpenMaya as om

        objects = cmds.ls(
            sl=True,
            objectsOnly=True,
            long=True
        ) or []

        shapes = []

        for obj in objects:

            if cmds.nodeType(obj) == "mesh":
                shapes.append(obj)
            else:
                shapes.extend(
                    cmds.listRelatives(
                        obj,
                        shapes=True,
                        noIntermediate=True,
                        fullPath=True,
                        type="mesh"
                    ) or []
                )

        shapes = list(dict.fromkeys(shapes))

        if not shapes:
            self.warning("Select polygon meshes first.")
            return

        mode = cmds.confirmDialog(
            title="Precision UV Check",
            message="Choose UV workflow:",
            button=[
                "0-1",
                "UDIM",
                "Tileable",
                "Cancel"
            ],
            defaultButton="0-1",
            cancelButton="Cancel",
            dismissString="Cancel"
        )

        if mode == "Cancel":
            return

        issues = {
            "Missing UVs": [],
            "Overlapping UVs": [],
            "Flipped UVs": [],
            "Zero Area UVs": [],
            "Outside Tile": [],
            "Invalid UVs": []
        }

        total_shells = 0
        total_faces = 0
        errors = []

        eps = 0.000001

        for shape in shapes:

            try:

                sl = om.MSelectionList()
                sl.add(shape)
                dag = sl.getDagPath(0)
                fn = om.MFnMesh(dag)

                uv_set = fn.currentUVSetName()
                face_count = fn.numPolygons

                total_faces += face_count

                if not uv_set:

                    issues["Missing UVs"].extend(
                        "{}.f[{}]".format(shape, i)
                        for i in range(face_count)
                    )
                    continue

                u, v = fn.getUVs(uv_set)

                counts, ids = fn.getAssignedUVs(
                    uv_set
                )

                vertex_counts, _ = fn.getVertices()

                if len(u):

                    shell_count, _ = (
                        fn.getUvShellsIds(uv_set)
                    )

                    total_shells += shell_count

                offset = 0
                valid_faces = []

                for fid in range(face_count):

                    face = "{}.f[{}]".format(
                        shape, fid
                    )

                    count = counts[fid]

                    indices = ids[
                        offset:offset + count
                    ]

                    offset += count

                    if (
                        count < 3
                        or count != vertex_counts[fid]
                    ):
                        issues["Missing UVs"].append(face)
                        continue

                    if any(
                        index < 0
                        or index >= len(u)
                        for index in indices
                    ):
                        issues["Invalid UVs"].append(face)
                        continue

                    coords = [
                        (float(u[i]), float(v[i]))
                        for i in indices
                    ]

                    if not all(
                        math.isfinite(x)
                        and math.isfinite(y)
                        for x, y in coords
                    ):
                        issues["Invalid UVs"].append(face)
                        continue

                    valid_faces.append(face)

                    area = 0.0

                    for i in range(count):

                        x1, y1 = coords[i]
                        x2, y2 = coords[(i+1) % count]

                        area += x1*y2 - x2*y1

                    area *= 0.5

                    if abs(area) < 1e-12:

                        issues["Zero Area UVs"].append(
                            face
                        )

                    elif area < 0:

                        issues["Flipped UVs"].append(
                            face
                        )

                    if mode == "0-1":

                        if any(
                            x < -eps or x > 1+eps
                            or y < -eps or y > 1+eps
                            for x, y in coords
                        ):
                            issues["Outside Tile"].append(
                                face
                            )

                    elif mode == "UDIM":

                        min_u = min(x for x,y in coords)
                        max_u = max(x for x,y in coords)
                        min_v = min(y for x,y in coords)
                        max_v = max(y for x,y in coords)

                        outside = (
                            min_u < -eps
                            or max_u > 10+eps
                            or min_v < -eps
                        )

                        cross_u = (
                            max_u-min_u > 2*eps
                            and math.floor(min_u+eps)
                            != math.floor(max_u-eps)
                        )

                        cross_v = (
                            max_v-min_v > 2*eps
                            and math.floor(min_v+eps)
                            != math.floor(max_v-eps)
                        )

                        if outside or cross_u or cross_v:

                            issues["Outside Tile"].append(
                                face
                            )

                # Native Maya UV overlap analysis.

                if valid_faces:

                    try:

                        faces = cmds.polyUVOverlap(
                            valid_faces,
                            overlappingComponents=True
                        ) or []

                        if faces:

                            expanded = cmds.ls(
                                faces,
                                flatten=True,
                                long=True
                            ) or []

                            issues[
                                "Overlapping UVs"
                            ].extend(expanded)

                    except Exception as exc:

                        errors.append(
                            "Overlap: " + str(exc)
                        )

            except Exception as exc:

                errors.append(
                    shape + ": " + str(exc)
                )

        for name in issues:
            issues[name] = list(dict.fromkeys(
                issues[name]
            ))

        window = "MEPrecisionUVReport"

        if cmds.window(window, exists=True):
            cmds.deleteUI(window, window=True)

        ui = cmds.window(
            window,
            title="Precision UV Check",
            widthHeight=(345, 390),
            sizeable=True
        )

        root = cmds.columnLayout(
            adjustableColumn=True,
            rowSpacing=7
        )

        cmds.text(
            label="UV ANALYSIS REPORT",
            font="boldLabelFont",
            height=30,
            backgroundColor=(0.34, 0.35, 0.45)
        )

        cmds.text(
            label="Workflow: " + mode
        )

        cmds.text(
            label="Faces: {} | Shells: {}".format(
                total_faces, total_shells
            ),
            height=25
        )

        cmds.separator(height=7, style="in")

        def select_items(items):

            if items:
                try:
                    cmds.select(
                        items, replace=True
                    )
                except Exception:
                    self.warning("Run UV Check again.")

        flagged = []

        for name, items in issues.items():

            flagged.extend(items)

            print(
                "[UV Check] {}: {}".format(
                    name, len(items)
                )
            )

            cmds.rowLayout(
                numberOfColumns=3,
                adjustableColumn=1,
                columnWidth3=(190, 50, 75),
                parent=root
            )

            cmds.text(label=name, align="left")

            color = (
                (0.30, 0.49, 0.38)
                if not items
                else (0.62, 0.40, 0.30)
            )

            cmds.text(
                label=str(len(items)),
                backgroundColor=color,
                height=24
            )

            cmds.button(
                label="Select",
                enable=bool(items),
                command=lambda *a, c=items:
                    select_items(c)
            )

            cmds.setParent(root)

        flagged = list(dict.fromkeys(flagged))

        cmds.separator(height=8, style="in")

        status = (
            "CHECK INCOMPLETE - See Script Editor"
            if errors
            else "{} flagged components".format(
                len(flagged)
            )
        )

        cmds.text(
            label=status,
            height=28
        )

        for error in errors:
            print("[UV Check] INCOMPLETE:", error)

        cmds.button(
            label="SELECT ALL FLAGGED",
            height=30,
            enable=bool(flagged),
            command=lambda *a:
                select_items(flagged)
        )

        cmds.button(
            label="OPEN UV EDITOR",
            height=30,
            command=self.uv_editor
        )

        cmds.text(
            label="Overlap / mirrored UVs may be intentional.",
            height=24
        )

        cmds.text(
            label="by Muhammed Eren",
            align="right",
            height=26
        )

        cmds.showWindow(ui)

    def build(self):

        self.fields = []
        self.qt_fields = []

        # Reuse existing workspace control.

        if cmds.workspaceControl(
            self.NAME, exists=True
        ):

            panel = self.NAME

            cmds.workspaceControl(
                panel,
                edit=True,
                retain=True,
                visible=True
            )

        else:

            panel = cmds.workspaceControl(
                self.NAME,
                label="Precision Transform LIVE",
                retain=True,
                floating=False,
                initialWidth=235,
                initialHeight=650
            )

        # Remove old panel content, not the dock.

        try:

            children = cmds.layout(
                panel,
                q=True,
                childArray=True
            ) or []

            for child in children:

                if cmds.layout(child, exists=True):
                    cmds.deleteUI(child, layout=True)

        except Exception:
            pass


        scroll = cmds.scrollLayout(
            childResizable=True,
            minChildWidth=175,
            verticalScrollBarAlwaysVisible=False,
            parent=panel
        )

        root = cmds.columnLayout(
            adjustableColumn=True,
            rowSpacing=6,
            parent=scroll
        )

        # ---------------------------------------------
        # COLOR SYSTEM
        # ---------------------------------------------

        topology = (0.255, 0.365, 0.427)
        creation = (0.294, 0.408, 0.384)
        inspect = (0.376, 0.365, 0.439)
        uv_color = (0.325, 0.365, 0.465)
        orange = (0.647, 0.486, 0.341)

        # ---------------------------------------------
        # XYZ TRANSFORM
        # ---------------------------------------------


        self.mode_control = cmds.radioButtonGrp(
            numberOfRadioButtons=2,
            labelArray2=["Absolute", "Offset"],
            columnWidth2=(85, 85),
            select=2,
            changeCommand=self.change_mode,
            parent=root
        )

        cmds.text(
            label="LIVE WORLD POSITION",
            font="boldLabelFont",
            align="left",
            height=24,
            parent=root
        )

        xyz = cmds.formLayout(
            parent=root,
            height=26,
            width=170,
            numberOfDivisions=100
        )

        for index, axis in enumerate(
            ["X", "Y", "Z"]
        ):

            left = round(index * 100 / 3)
            right = round((index + 1) * 100 / 3)

            axis_label = cmds.text(
                label=axis,
                width=12,
                align="left",
                parent=xyz
            )

            field = cmds.floatField(
                value=0.0,
                precision=3,
                width=35,
                backgroundColor=(
                    0.208, 0.294, 0.341
                ),
                changeCommand=lambda *a, i=index:
                    self.apply(i),
                parent=xyz
            )

            self.fields.append(field)

            cmds.formLayout(
                xyz,
                e=True,
                attachForm=[
                    (axis_label, "top", 4),
                    (field, "top", 2),
                    (field, "bottom", 2)
                ],
                attachPosition=[
                    (axis_label, "left", 0, left),
                    (field, "left", 14, left),
                    (
                        field,
                        "right",
                        4 if index < 2 else 0,
                        right
                    )
                ]
            )

        cmds.setParent(root)

        cmds.separator(
            height=8,
            style="in"
        )

        # ---------------------------------------------
        # UI HELPERS
        # ---------------------------------------------

        def button(parent, label, callback, color):

            return cmds.button(
                label=label,
                height=29,
                backgroundColor=color,
                enableBackground=True,
                command=callback,
                parent=parent
            )

        _me_grids = []
        _me_resizing = False
        _me_last_width = None

        def responsive_grid(parent, tools):

            form = cmds.formLayout(
                parent=parent,
                width=170,
                height=max(30, len(tools) * 33 - 4),
                numberOfDivisions=100
            )

            buttons = []

            for label, callback, color in tools:

                b = button(
                    form,
                    label,
                    callback,
                    color
                )

                buttons.append(b)

            _me_grids.append((form, buttons))

            # Start with a safe single column.
            for i, b in enumerate(buttons):

                cmds.formLayout(
                    form,
                    e=True,
                    attachForm=[
                        (b, "left", 0),
                        (b, "right", 0),
                        (b, "top", i * 33)
                    ]
                )

            cmds.setParent(parent)

            return form


        def me_reflow(*args):

            nonlocal _me_resizing
            nonlocal _me_last_width

            if _me_resizing:
                return

            if not cmds.scrollLayout(
                scroll, exists=True
            ):
                return

            _me_resizing = True

            try:

                available = cmds.scrollLayout(
                    scroll,
                    q=True,
                    width=True
                )

                if available <= 1:
                    return

                if _me_last_width == available:
                    return

                _me_last_width = available

                usable = max(140, available - 28)

                # Adapt to dock width.
                if usable >= 450:
                    columns = 3
                elif usable >= 285:
                    columns = 2
                else:
                    columns = 1

                button_height = 29
                spacing = 4

                for form, buttons in _me_grids:

                    if not cmds.formLayout(
                        form, exists=True
                    ):
                        continue

                    count = len(buttons)

                    if count == 0:
                        continue

                    cols = min(columns, count)

                    rows = (
                        count + cols - 1
                    ) // cols

                    height = (
                        rows * button_height
                        + (rows - 1) * spacing
                    )

                    for r in range(rows):

                        row_buttons = buttons[
                            r * cols:(r + 1) * cols
                        ]

                        row_count = len(row_buttons)

                        for c, b in enumerate(row_buttons):

                            left = round(
                                100 * c / row_count
                            )

                            right = round(
                                100 * (c + 1) / row_count
                            )

                            top = r * (
                                button_height + spacing
                            )

                            cmds.formLayout(
                                form,
                                e=True,
                                attachNone=[
                                    (b, "bottom")
                                ],
                                attachForm=[
                                    (b, "top", top)
                                ],
                                attachPosition=[
                                    (
                                        b,
                                        "left",
                                        0 if c == 0 else 2,
                                        left
                                    ),
                                    (
                                        b,
                                        "right",
                                        0 if c == row_count-1 else 2,
                                        right
                                    )
                                ]
                            )

                    cmds.formLayout(
                        form,
                        e=True,
                        height=height
                    )

            except Exception as exc:

                _me_last_width = None
                print("[ME Responsive]", str(exc))

            finally:

                _me_resizing = False


        def pair_row(parent, tools, color):

            form = cmds.formLayout(
                height=29,
                parent=parent
            )

            a = button(
                form,
                tools[0][0],
                tools[0][1],
                color
            )

            b = button(
                form,
                tools[1][0],
                tools[1][1],
                color
            )

            cmds.formLayout(
                form,
                edit=True,
                attachForm=[
                    (a, "left", 0),
                    (a, "top", 0),
                    (a, "bottom", 0),
                    (b, "right", 0),
                    (b, "top", 0),
                    (b, "bottom", 0)
                ],
                attachPosition=[
                    (a, "right", 2, 50),
                    (b, "left", 2, 50)
                ]
            )

            cmds.setParent(parent)

        # ---------------------------------------------
        # MODELING SECTION
        # ---------------------------------------------

        model_frame = cmds.frameLayout(
            label="MODELING TOOLS",
            collapsable=True,
            collapse=False,
            marginWidth=4,
            marginHeight=5,
            parent=root
        )

        model_root = cmds.columnLayout(
            adjustableColumn=True,
            rowSpacing=5,
            parent=model_frame
        )

        responsive_grid(
            model_root,
            [
                ("CONNECT",
                 self.connect_edges, topology),

                ("SLICE",
                 self.slice_tool, topology),

                ("BRIDGE",
                 self.bridge_edges, topology),

                ("SMART EXTRUDE",
                 self.smart_extrude, topology),

                ("DUPLICATE FACE",
                 self.duplicate_faces, creation),

                ("EDGE > CURVE",
                 self.edges_to_curve, creation),

                ("MESH CHECK",
                 self.mesh_check, inspect)
            ]
        )

        # Keep orange BOX at bottom.

        button(
            model_root,
            "BOX",
            self.create_box,
            orange
        )

        # Preserve optional dock save tool.

        if hasattr(self, "save_dock"):

            button(
                model_root,
                "SAVE DOCK POSITION",
                self.save_dock,
                inspect
            )

        cmds.setParent(root)

        # ---------------------------------------------
        # UV SECTION
        # ---------------------------------------------

        uv_frame = cmds.frameLayout(
            label="UV TOOLS",
            collapsable=True,
            collapse=True,
            marginWidth=4,
            marginHeight=5,
            parent=root
        )

        uv_root = cmds.columnLayout(
            adjustableColumn=True,
            rowSpacing=5,
            parent=uv_frame
        )

        responsive_grid(
            uv_root,
            [
                ("UV EDITOR",
                 self.uv_editor, inspect),

                ("CHECKER MAP",
                 self.me_checker, inspect),

                ("UV DISTORTION",
                 self.me_uv_distortion, inspect),

                ("UV CHECK",
                 self.uv_check, inspect)
            ]
        )

        checker_settings = cmds.frameLayout(
            label="CHECKER SETTINGS",
            collapsable=True,
            collapse=True,
            marginWidth=4,
            marginHeight=5,
            parent=uv_root
        )

        checker_settings_root = cmds.columnLayout(
            adjustableColumn=True,
            rowSpacing=4,
            parent=checker_settings
        )

        checker_menu = cmds.optionMenu(
            label="Grid",
            parent=checker_settings_root
        )

        for grid_value in (8, 16, 32, 64, 128):

            cmds.menuItem(
                label=str(grid_value),
                parent=checker_menu
            )

        cmds.optionMenu(
            checker_menu,
            edit=True,
            value=str(self.me_checker_grid_size()),
            changeCommand=self.me_change_checker_grid
        )

        cmds.setParent(uv_root)

        cmds.separator(
            height=6,
            style="in",
            parent=uv_root
        )

        # CUT / SEW always side by side.

        pair_row(
            uv_root,
            [
                (
                    "CUT",
                    lambda *a:
                        self.me_uv_action("cut")
                ),
                (
                    "SEW",
                    lambda *a:
                        self.me_uv_action("sew")
                )
            ],
            uv_color
        )

        # Responsive UV editing tools.

        unwrap_tools = [
            ("UNFOLD", "unfold"),
            ("STRAIGHTEN UV", "straighten"),
            ("ORIENT SHELLS", "orient"),
            ("STACK SIMILAR", "stack"),
            ("LAYOUT / PACK", "layout")
        ]

        responsive_grid(
            uv_root,
            [
                (
                    label,
                    lambda *a, k=action:
                        self.me_uv_action(k),
                    uv_color
                )
                for label, action in unwrap_tools
            ]
        )

        cmds.separator(
            height=7,
            style="in",
            parent=uv_root
        )

        cmds.text(
            label="TEXEL DENSITY",
            align="left",
            font="boldLabelFont",
            height=22,
            parent=uv_root
        )

        cmds.text(
            label="Texture Resolution",
            align="left",
            height=18,
            parent=uv_root
        )

        self._me_td_res_ui = cmds.optionMenu(
            parent=uv_root,
            height=25
        )

        for resolution in (
            512, 1024, 2048, 4096, 8192
        ):

            cmds.menuItem(
                label=str(resolution),
                parent=self._me_td_res_ui
            )

        cmds.optionMenu(
            self._me_td_res_ui,
            e=True,
            value="2048"
        )

        cmds.setParent(uv_root)

        cmds.text(
            label='Density (px/cm)',
            align="left",
            height=18,
            parent=uv_root
        )

        self._me_td_value_ui = cmds.floatField(
            value=10.24,
            precision=4,
            minValue=0.001,
            height=28,
            backgroundColor=(0.208, 0.294, 0.341),
            parent=uv_root
        )

        # ---------------------------------------------
        # QUICK DENSITY PRESETS
        # ---------------------------------------------

        def me_td_preset(value, *args):

            cmds.floatField(
                self._me_td_value_ui,
                e=True,
                value=float(value)
            )

        preset_form = cmds.formLayout(
            height=25,
            numberOfDivisions=100,
            parent=uv_root
        )

        for index, value in enumerate(
            (2.56, 5.12, 10.24, 20.48)
        ):

            preset_button = cmds.button(
                label=str(value),
                height=25,
                backgroundColor=(0.325, 0.365, 0.465),
                command=lambda *a, v=value:
                    me_td_preset(v),
                parent=preset_form
            )

            cmds.formLayout(
                preset_form,
                e=True,
                attachForm=[
                    (preset_button, "top", 0),
                    (preset_button, "bottom", 0)
                ],
                attachPosition=[
                    (
                        preset_button,
                        "left",
                        0 if index == 0 else 2,
                        index * 25
                    ),
                    (
                        preset_button,
                        "right",
                        0 if index == 3 else 2,
                        (index + 1) * 25
                    )
                ]
            )

        cmds.setParent(uv_root)

        self._me_td_status_ui = cmds.text(
            label='Ready - px/cm',
            height=23,
            align="left",
            parent=uv_root
        )

        pair_row(
            uv_root,
            [
                (
                    "GET",
                    lambda *a:
                        self.me_uv_action(
                            "density_get"
                        )
                ),
                (
                    "SET",
                    lambda *a:
                        self.me_uv_action(
                            "density_set"
                        )
                )
            ],
            uv_color
        )


        # ---------------------------------------------
        # VERSION / UPDATE
        # ---------------------------------------------

        cmds.setParent(root)

        # Deferred: updating rebuilds this panel and
        # deletes the button that started it.
        button(
            root,
            "UPDATE  (v{})".format(__version__),
            lambda *a: cmds.evalDeferred(check_for_update),
            inspect
        )

        # ---------------------------------------------
        # SIGNATURE
        # ---------------------------------------------

        cmds.setParent(root)

        cmds.separator(
            height=7,
            style="in"
        )

        signature = cmds.text(
            label="by Muhammed Eren",
            align="right",
            height=32,
            parent=root
        )

        try:

            ptr = omui.MQtUtil.findControl(signature)

            if ptr:

                widget = wrapInstance(
                    int(ptr), QtWidgets.QWidget
                )

                widget.setStyleSheet(
                    "color: #FFFFFF;"
                    "font-style: italic;"
                    "font-size: 16px;"
                )

        except Exception:
            pass

        # Keep existing live coordinate focus logic.

        for field in self.fields:

            ptr = omui.MQtUtil.findControl(field)

            widget = (
                wrapInstance(
                    int(ptr),
                    QtWidgets.QWidget
                )
                if ptr else None
            )

            self.qt_fields.append(widget)


        # Reflow only when the dock changes size.
        cmds.scrollLayout(
            scroll,
            edit=True,
            resizeCommand=me_reflow
        )

        # Initial layout after Maya finishes docking.
        cmds.evalDeferred(me_reflow)




_INSTANCE = None


def show():
    global _INSTANCE

    if _INSTANCE is not None:
        try:
            _INSTANCE.stop()
        except Exception:
            pass

    _INSTANCE = PrecisionTransformLive()
    return _INSTANCE



# ME_WORKSPACE_RESTORE_FIX_V1
# Persistent Maya Workspace integration

import maya.cmds as _me_cmds

_ME_UI_SCRIPT = (
    "import precision_transform_autostart as _pt; "
    "_pt._me_workspace_ui()"
)


def _me_workspace_ui():
    global _INSTANCE

    name = PrecisionTransformLive.NAME

    # Reuse the existing live panel.
    if _INSTANCE is not None:
        if _me_cmds.workspaceControl(
            name, exists=True
        ):
            return _INSTANCE

        try:
            _INSTANCE.stop()
        except Exception:
            pass

    # Build UI inside the restored control.
    _INSTANCE = PrecisionTransformLive()

    return _INSTANCE


def show():
    name = PrecisionTransformLive.NAME

    instance = _me_workspace_ui()

    if _me_cmds.workspaceControl(
        name, exists=True
    ):
        # Tell Maya how to rebuild this UI
        # when a saved workspace is restored.
        _me_cmds.workspaceControl(
            name,
            edit=True,
            uiScript=_ME_UI_SCRIPT
        )

        _me_cmds.workspaceControl(
            name,
            edit=True,
            restore=True
        )

    return instance


# ME_GITHUB_UPDATER_V1
# UPDATE button: installs a newer version from GitHub.
# Network is used only when the button is pressed.

_UPDATE_API = "https://api.github.com/repos/{repo}/commits/HEAD"
_UPDATE_RAW = "https://raw.githubusercontent.com/{repo}/{ref}/{name}"
_UPDATE_FILE = "precision_transform_autostart.py"


def _me_version_tuple(text):
    return tuple(int(x) for x in str(text).strip().split("."))


def _me_http_get(url, accept=None):
    import urllib.request

    headers = {
        "User-Agent": "PrecisionTransformLive",
        "Cache-Control": "no-cache"
    }

    if accept:
        headers["Accept"] = accept

    request = urllib.request.Request(url, headers=headers)

    with urllib.request.urlopen(request, timeout=15) as response:
        return response.read()


def _me_update_ref():
    # Read all files from one exact commit, so a
    # half-refreshed GitHub cache cannot mix versions.
    try:
        ref = _me_http_get(
            _UPDATE_API.format(repo=UPDATE_REPO),
            "application/vnd.github.sha"
        ).decode("ascii").strip()

        if len(ref) == 40:
            return ref

    except Exception:
        pass

    return "HEAD"


def _me_update_info():
    import json

    ref = _me_update_ref()

    info = json.loads(
        _me_http_get(
            _UPDATE_RAW.format(
                repo=UPDATE_REPO, ref=ref, name="version.json"
            )
        ).decode("utf-8-sig")
    )

    _me_version_tuple(info["version"])
    info["ref"] = ref
    return info


def _me_update_download(info):
    import hashlib
    import re

    data = _me_http_get(
        _UPDATE_RAW.format(
            repo=UPDATE_REPO, ref=info["ref"], name=_UPDATE_FILE
        )
    )

    if hashlib.sha256(data).hexdigest() != info["sha256"]:
        raise RuntimeError(
            "Downloaded file does not match version.json. "
            "Try again in a few minutes."
        )

    text = data.decode("utf-8")
    compile(text, _UPDATE_FILE, "exec")

    match = re.search(
        r'^__version__ = "([^"]+)"', text, re.MULTILINE
    )

    if not match or match.group(1) != info["version"]:
        raise RuntimeError("Version number mismatch.")

    return data


def _me_write_module(path, data):
    import importlib.util
    import os

    temp = path + ".download"

    with open(temp, "wb") as handle:
        handle.write(data)

    os.replace(temp, path)

    # Never let Maya reuse stale compiled code.
    try:
        os.remove(importlib.util.cache_from_source(path))
    except OSError:
        pass


def _me_reload_tool():
    import importlib
    import sys

    if _INSTANCE is not None:
        _INSTANCE.stop()

    module = importlib.reload(sys.modules[__name__])
    module.show()
    return module


def _me_install_update(data):
    import os

    path = os.path.splitext(os.path.abspath(__file__))[0] + ".py"

    with open(path, "rb") as handle:
        previous = handle.read()

    folder = os.path.join(
        os.path.dirname(path), "precision_transform_backups"
    )

    os.makedirs(folder, exist_ok=True)

    backup = os.path.join(
        folder,
        "precision_transform_v{}.py.bak".format(__version__)
    )

    with open(backup, "wb") as handle:
        handle.write(previous)

    # Keep these: reload replaces this module's globals.
    write_module = _me_write_module
    reload_tool = _me_reload_tool

    try:
        write_module(path, data)
        return reload_tool()

    except Exception as exc:
        write_module(path, previous)
        reload_tool()
        raise RuntimeError(
            "New version could not start, the previous "
            "version was restored. ({})".format(exc)
        )


def _me_update_message(message):
    _me_cmds.confirmDialog(
        title="Precision Transform Update",
        message=message,
        button=["OK"]
    )


def check_for_update(*args):
    message = _me_update_message

    if not UPDATE_REPO:
        message("The GitHub address is not set yet.")
        return

    try:
        _me_cmds.waitCursor(state=True)

        try:
            info = _me_update_info()
        finally:
            _me_cmds.waitCursor(state=False)

        latest = info["version"]

        if _me_version_tuple(latest) <= _me_version_tuple(
            __version__
        ):
            message(
                "You have the latest version (v{}).".format(
                    __version__
                )
            )
            return

        answer = _me_cmds.confirmDialog(
            title="Precision Transform Update",
            message=(
                "New version: v{}\nInstalled: v{}\n\n"
                "What's new:\n{}"
            ).format(
                latest, __version__, info.get("notes") or "-"
            ),
            button=["Update", "Cancel"],
            defaultButton="Update",
            cancelButton="Cancel",
            dismissString="Cancel"
        )

        if answer != "Update":
            return

        _me_cmds.waitCursor(state=True)

        try:
            data = _me_update_download(info)
        finally:
            _me_cmds.waitCursor(state=False)

        _me_install_update(data)
        message("Updated to v{}.".format(latest))

    except Exception as exc:
        message("Update failed:\n{}".format(exc))
