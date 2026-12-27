"""The knowledge layer: sellers, places and categories as a graph (notebook Section 7)."""
import hashlib

import pandas as pd
from rdflib import Graph, Literal, Namespace
from rdflib.namespace import RDF, RDFS, SKOS, XSD

from .pipeline import ROOT, F, data_dir

KG_DIR = ROOT / "kg"
OL = Namespace("https://example.org/olist/")
SDO = Namespace("https://schema.org/")

# our classes, and the public class each one maps to
CLASSES = {"Order": SDO.Order, "OrderItem": SDO.OrderItem, "Product": SDO.Product, "Seller": SDO.Organization,
           "Customer": SDO.Person, "ZipPrefix": SDO.Place, "State": SDO.State, "Region": SDO.AdministrativeArea,
           "Category": SKOS.Concept}
# property, the class it starts from, the class it points to
PROPERTIES = [("orderedItem", "Order", "OrderItem"), ("product", "OrderItem", "Product"), ("seller", "OrderItem", "Seller"),
              ("category", "Product", "Category"), ("customer", "Order", "Customer"), ("location", "Seller", "ZipPrefix"),
              ("location", "Customer", "ZipPrefix"), ("containedInPlace", "ZipPrefix", "State"),
              ("containedInPlace", "State", "Region")]


def load_source():
    """Read the sellers (with the location of their zip prefix), the categories and the region table."""
    raw = data_dir()
    sellers = pd.read_csv(raw / F["sellers"]).rename(columns={"seller_zip_code_prefix": "zip"})
    geo = pd.read_csv(raw / F["geo"], usecols=[0, 1, 2, 4], dtype={"geolocation_lat": "float32", "geolocation_lng": "float32"})
    geo.columns = ["zip", "lat", "lng", "state"]
    geo = geo[geo.zip.isin(sellers.zip) & geo.lat.between(-34, 5.5) & geo.lng.between(-74, -34)]
    places = geo.groupby("zip").agg(lat=("lat", "median"), lng=("lng", "median"), zip_state=("state", lambda s: s.mode().iat[0]))
    names = pd.read_csv(raw / F["categories"], encoding="utf-8-sig")
    names.columns = ["category_pt", "category_en"]
    used = pd.read_csv(raw / F["products"]).product_category_name.dropna().unique()
    categories = pd.DataFrame({"category_pt": sorted(used)}).merge(names, how="left")
    return sellers.join(places, on="zip"), categories, pd.read_csv(KG_DIR / "state_regions.csv")


def build_graph(sellers, categories, state_regions):
    """Every g.add(...) stores one fact: (thing, relationship, other thing)."""
    g = Graph()
    for name, public_class in CLASSES.items():
        g.add((OL[name], RDF.type, RDFS.Class))
        g.add((OL[name], RDFS.subClassOf, public_class))
    for name, start, end in PROPERTIES:
        g.add((SDO[name], RDFS.domain, OL[start]))
        g.add((SDO[name], RDFS.range, OL[end]))
    for row in state_regions.itertuples():
        state = OL["state/" + row.state]
        region = OL["region/" + row.region.replace("-", "")]
        g.add((region, RDF.type, OL.Region))
        g.add((region, SDO.name, Literal(row.region)))
        g.add((state, RDF.type, OL.State))
        g.add((state, SDO.name, Literal(row.name, lang="pt")))
        g.add((state, SDO.containedInPlace, region))
    for row in categories.itertuples():
        category = OL["category/" + row.category_pt]
        g.add((category, RDF.type, OL.Category))
        g.add((category, SKOS.prefLabel, Literal(row.category_pt, lang="pt")))
        if pd.notna(row.category_en):
            g.add((category, SKOS.prefLabel, Literal(row.category_en, lang="en")))
    for row in sellers.itertuples():
        seller, place = OL["seller/" + row.seller_id], OL[f"zip/{row.zip:05d}"]
        g.add((seller, RDF.type, OL.Seller))
        g.add((seller, SDO.location, place))
        g.add((seller, OL.declaredState, OL["state/" + row.seller_state]))
        g.add((place, RDF.type, OL.ZipPrefix))
        if pd.notna(row.lat):
            g.add((place, SDO.latitude, Literal(f"{row.lat:.4f}", datatype=XSD.decimal)))
            g.add((place, SDO.longitude, Literal(f"{row.lng:.4f}", datatype=XSD.decimal)))
            g.add((place, SDO.containedInPlace, OL["state/" + row.zip_state]))
    return g


def fingerprint(g):
    """SHA-256 of all the facts in sorted order, so the same facts always give the same fingerprint."""
    lines = sorted(line for line in g.serialize(format="nt").splitlines() if line)
    return hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()


PREFIXES = {"ol": OL, "schema": SDO, "skos": SKOS}


def ask(g, query):
    """Run a question on the graph. Rows are sorted, so their order never matters."""
    rows = g.query(query, initNs=PREFIXES)
    return sorted([str(value).split("/")[-1] for value in row] for row in rows)
