"""Execute notebooks/supplier_delivery_analysis.ipynb in-process and record real outputs & PNG plots."""

from __future__ import annotations

import ast
import base64
import contextlib
import io
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nbformat as nbf


def execute_notebook(nb_path: Path) -> None:
    """Execute each code cell in nb_path and save outputs + display images into the .ipynb."""
    nb = nbf.read(nb_path, as_version=4)
    ns: dict[str, object] = {}
    orig_cwd = Path.cwd()
    os.chdir(nb_path.parent)

    # Track figures created during each cell
    exec_count = 0
    try:
        for cell in nb.cells:
            if cell.cell_type != "code":
                continue
            exec_count += 1
            cell.execution_count = exec_count
            cell.outputs = []

            code = cell.source
            stdout_buf = io.StringIO()
            plt.close("all")

            # Intercept plt.show() so figures stay open until we capture them
            captured_pngs: list[str] = []

            def _capture_show(*args, **kwargs):
                for fig_num in plt.get_fignums():
                    fig = plt.figure(fig_num)
                    buf = io.BytesIO()
                    fig.savefig(buf, format="png", dpi=140, bbox_inches="tight")
                    captured_pngs.append(base64.b64encode(buf.getvalue()).decode("ascii"))
                plt.close("all")

            orig_show = plt.show
            plt.show = _capture_show
            try:
                tree = ast.parse(code, mode="exec")
                last_expr_val = None
                has_last_expr = False
                if tree.body and isinstance(tree.body[-1], ast.Expr):
                    last_node = tree.body.pop()
                    expr_code = compile(ast.Expression(last_node.value), "<cell>", "eval")
                    has_last_expr = True
                body_code = compile(tree, "<cell>", "exec")

                with contextlib.redirect_stdout(stdout_buf):
                    exec(body_code, ns, ns)
                    if has_last_expr:
                        last_expr_val = eval(expr_code, ns, ns)
            finally:
                plt.show = orig_show

            out_text = stdout_buf.getvalue()
            if out_text:
                cell.outputs.append(nbf.v4.new_output("stream", name="stdout", text=out_text))

            # Capture any un-shown open figures too
            if plt.get_fignums():
                _capture_show()

            for png_b64 in captured_pngs:
                cell.outputs.append(
                    nbf.v4.new_output(
                        "display_data",
                        data={"image/png": png_b64, "text/plain": ["<Figure>"]},
                        metadata={},
                    )
                )

            if has_last_expr and last_expr_val is not None:
                data_bundle: dict[str, object] = {"text/plain": repr(last_expr_val)}
                if hasattr(last_expr_val, "_repr_html_"):
                    data_bundle["text/html"] = last_expr_val._repr_html_()
                cell.outputs.append(
                    nbf.v4.new_output(
                        "execute_result",
                        execution_count=exec_count,
                        data=data_bundle,
                        metadata={},
                    )
                )
    finally:
        os.chdir(orig_cwd)

    nbf.write(nb, nb_path)
    print(f"Executed {exec_count} code cells and saved outputs in {nb_path}")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    execute_notebook(root / "notebooks" / "supplier_delivery_analysis.ipynb")
