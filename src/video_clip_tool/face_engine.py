from __future__ import annotations

import warnings
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

# insightface 0.7.3 still calls SimilarityTransform.estimate(); scikit-image >=0.26 warns.
warnings.filterwarnings(
    "ignore",
    category=FutureWarning,
    message=r".*`estimate` is deprecated.*SimilarityTransform",
)

from insightface.app import FaceAnalysis


@dataclass
class FaceDetection:
    bbox: list[float]
    embedding: np.ndarray
    score: float


@dataclass
class ReferenceEmbeddings:
    individual: list[np.ndarray]
    prototype: np.ndarray


def _providers(use_coreml: bool) -> list[str]:
    if use_coreml:
        return ["CoreMLExecutionProvider", "CPUExecutionProvider"]
    return ["CPUExecutionProvider"]


class FaceEngine:
    def __init__(
        self,
        use_coreml: bool = True,
        min_detector_score: float = 0.5,
        pick_largest_face: bool = True,
    ) -> None:
        self.min_detector_score = min_detector_score
        self.pick_largest_face = pick_largest_face
        self._app = FaceAnalysis(
            name="buffalo_l",
            providers=_providers(use_coreml),
        )
        self._app.prepare(ctx_id=-1, det_size=(640, 640))

    def detect_faces(self, image_bgr: np.ndarray) -> list[FaceDetection]:
        faces = self._app.get(image_bgr)
        results: list[FaceDetection] = []
        for face in faces:
            score = float(getattr(face, "det_score", 0.0))
            if score < self.min_detector_score:
                continue
            bbox = face.bbox.astype(float).tolist()
            emb = np.asarray(face.embedding, dtype=np.float32)
            emb = _normalize(emb)
            results.append(FaceDetection(bbox=bbox, embedding=emb, score=score))
        return results

    def detect_primary_face(self, image_bgr: np.ndarray) -> FaceDetection | None:
        faces = self.detect_faces(image_bgr)
        if not faces:
            return None
        if self.pick_largest_face:
            return max(faces, key=_bbox_area)
        return max(faces, key=lambda f: f.score)

    def load_reference_embeddings(self, ref_paths: list[Path]) -> ReferenceEmbeddings:
        embeddings: list[np.ndarray] = []
        for path in sorted(ref_paths):
            img = cv2.imread(str(path))
            if img is None:
                raise ValueError(f"Could not read reference image: {path}")
            face = self.detect_primary_face(img)
            if face is None:
                raise ValueError(f"No face detected in reference image: {path}")
            embeddings.append(face.embedding)
        if not embeddings:
            raise ValueError("No reference embeddings produced")
        stacked = np.stack(embeddings, axis=0)
        prototype = _normalize(stacked.mean(axis=0))
        return ReferenceEmbeddings(individual=embeddings, prototype=prototype)


def _normalize(vec: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(vec)
    if norm < 1e-8:
        return vec.astype(np.float32)
    return (vec / norm).astype(np.float32)


def _bbox_area(det: FaceDetection) -> float:
    x1, y1, x2, y2 = det.bbox
    return max(0.0, x2 - x1) * max(0.0, y2 - y1)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b))
