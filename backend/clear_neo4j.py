from neo4j import GraphDatabase
from app.core.settings import get_settings

settings = get_settings()
driver = GraphDatabase.driver(settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password))
try:
    with driver.session() as session:
        result = session.run("MATCH (n) RETURN count(n) as cnt").single()
        before = result["cnt"]
        session.run("MATCH (n) DETACH DELETE n")
        result = session.run("MATCH (n) RETURN count(n) as cnt").single()
        after = result["cnt"]
        print(f"Cleared graph. Before: {before} nodes, After: {after} nodes")
finally:
    driver.close()
