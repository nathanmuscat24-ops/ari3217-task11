"""Check the graph against the rules in kg/shapes.ttl (SHACL)."""

import pandas as pd
import pyshacl
from rdflib import Graph, Namespace
from rdflib.namespace import RDF

from .knowledge import KG_DIR

SH = Namespace("http://www.w3.org/ns/shacl#")


def check_rules(g):
    """Report each broken rule, its severity and the affected node."""
    rules = Graph().parse(KG_DIR / "shapes.ttl", format="turtle")
    _, report, _ = pyshacl.validate(g, shacl_graph=rules, inference="none")
    rows = [(str(report.value(r, SH.resultSeverity)).split("#")[-1],
             str(report.value(r, SH.resultMessage)),
             str(report.value(r, SH.focusNode)).split("/")[-1])
            for r in report.subjects(RDF.type, SH.ValidationResult)]
    return pd.DataFrame(rows, columns=["severity", "message", "node"])
