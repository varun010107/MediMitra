"""Run from TrustSkin-AI with python ../skin_service/check_model.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from fastapi.testclient import TestClient
from scipy.special import softmax
import numpy as np
import pandas as pd

from skin_api import app


def check():
    with TestClient(app) as client:
        info = client.get("/model-info").raise_for_status().json()
        assert info["experiment"] == "cnxt_strong"
        assert info["architecture_name"] == "ConvNeXt-Tiny"
        assert info["preprocessing"]["size"] == [224, 224]
        for prefix in ("", "/api", "/api/v1"):
            models = client.get(prefix + "/models").raise_for_status().json()
            assert [m["id"] for m in models if m["service_enabled"]] == ["cnxt_strong"]
            assert not client.get(prefix + "/models/lesion_ce").json()["service_enabled"]
        print(info["experiment"], info["device"], info["model_version"])
        split = pd.read_csv("outputs/val_lesion.csv")
        with np.load("results_improve/runs/cnxt_strong/logits.npz") as z:
            logits = z["val"]
        samples = split.groupby("dx").head(1)
        for index, row in samples.iterrows():
            image = Path(row.image_path.replace(chr(92), "/"))
            files = {"file": (image.name, image.read_bytes(), "image/jpeg")}
            expected = softmax(logits[index].astype(float) / info["temperature"])
            plain = None
            for endpoint in ("/predict", "/predict-gradcam"):
                result = client.post(endpoint, files=files).raise_for_status().json()
                assert result["model"]["id"] == "cnxt_strong"
                observed = [result["probabilities"][info["class_index_mapping"][str(i)]] for i in range(7)]
                # Batched study logits and single-image CUDA kernels differ slightly.
                assert np.argmax(observed) == np.argmax(expected)
                np.testing.assert_allclose(observed, expected, atol=0.001, rtol=0)
                if plain is None:
                    plain = observed
                else:
                    np.testing.assert_allclose(observed, plain, atol=1e-6)
                if endpoint == "/predict-gradcam":
                    for method in ("gradcam", "gradcam++"):
                        cam = result["explanations"][method]
                        assert cam["target_layer"] == "stages[-1].blocks[-1]"
                        assert cam["target_class"] == result["top_candidate"]
                        assert cam["overlay"].startswith("data:image/png;base64,")
            print(image.stem, "verified")
        assert client.post("/predict", files={"file": ("bad.jpg", b"bad")}).status_code == 400


if __name__ == "__main__":
    check()
