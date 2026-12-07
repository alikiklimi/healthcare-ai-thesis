"""A tiny SYNTHETIC dermatology ONNX model: random weights, never trained, no data involved.

image (N,3,224,224) → channel means → linear → logits (N, n_classes). Used by the backend tests and by
the end-to-end tests (frontend/playwright.config.ts), so the real-model code path runs without the
research model's weights.

    python -m tests.synthetic_onnx <out.onnx>    # from backend/; prints the file's SHA-256
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
from onnx import TensorProto, helper, numpy_helper


def build(path: Path, n_classes: int = 7, seed: int = 0) -> str:
    """Write the model to `path` and return its SHA-256."""
    rng = np.random.default_rng(seed)
    w = numpy_helper.from_array(rng.normal(size=(3, n_classes)).astype(np.float32), "w")
    b = numpy_helper.from_array(rng.normal(size=(n_classes,)).astype(np.float32), "b")
    graph = helper.make_graph(
        [helper.make_node("ReduceMean", ["image"], ["m"], axes=[2, 3], keepdims=0),
         helper.make_node("MatMul", ["m", "w"], ["mw"]),
         helper.make_node("Add", ["mw", "b"], ["logits"])],
        "synthetic",
        [helper.make_tensor_value_info("image", TensorProto.FLOAT, ["N", 3, 224, 224])],
        [helper.make_tensor_value_info("logits", TensorProto.FLOAT, ["N", n_classes])],
        initializer=[w, b],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    model.ir_version = 8
    Path(path).write_bytes(model.SerializeToString())
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


if __name__ == "__main__":
    print(build(Path(sys.argv[1])))
