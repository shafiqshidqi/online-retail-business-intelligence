"""Execute all cells of 02_EXPLORATORY_DATA_ANALYSIS.ipynb directly and embed real outputs + plots."""
import base64
import io
import contextlib
import nbformat as nbf
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent.parent
NB_PATH = BASE_DIR / "02_EXPLORATORY_DATA_ANALYSIS.ipynb"
EDA_CHART_DIR = BASE_DIR / "reports" / "eda_charts"
EDA_CHART_DIR.mkdir(parents=True, exist_ok=True)


def execute_notebook():
    with open(NB_PATH, "r", encoding="utf-8") as f:
        nb = nbf.read(f, as_version=4)

    ns = {"display": lambda obj: print(obj.to_string() if hasattr(obj, "to_string") else repr(obj))}
    exec_count = 1
    chart_idx = 1

    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        code = cell["source"]
        # Replace plt.show() with custom hook to capture PNG
        buf_out = io.StringIO()
        outputs = []

        def custom_show():
            nonlocal chart_idx
            fig = plt.gcf()
            img_buf = io.BytesIO()
            fig.savefig(img_buf, format="png", dpi=130, bbox_inches="tight")
            img_buf.seek(0)
            png_bytes = img_buf.read()
            (EDA_CHART_DIR / f"eda_chart_{chart_idx:02d}.png").write_bytes(png_bytes)
            chart_idx += 1
            b64 = base64.b64encode(png_bytes).decode("ascii")
            outputs.append(nbf.v4.new_output(
                output_type="display_data",
                data={"image/png": b64, "text/plain": ["<Figure>"]},
                metadata={}
            ))
            plt.close(fig)

        plt.show = custom_show

        with contextlib.redirect_stdout(buf_out):
            exec(compile(code, f"<cell-{exec_count}>", "exec"), ns)

        stdout_text = buf_out.getvalue()
        if stdout_text:
            outputs.insert(0, nbf.v4.new_output(
                output_type="stream",
                name="stdout",
                text=stdout_text
            ))

        cell["outputs"] = outputs
        cell["execution_count"] = exec_count
        exec_count += 1
        print(f"Executed cell {exec_count - 1} (outputs: {len(outputs)})")

    with open(NB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"Saved executed notebook with outputs to {NB_PATH}")


if __name__ == "__main__":
    execute_notebook()
