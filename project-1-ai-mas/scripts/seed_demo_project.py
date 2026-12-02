#!/usr/bin/env python3
"""Initialize a local sample Git repository and seed a demo user + project into the DB."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.database import SessionLocal, init_db
from app.core.security import hash_password
from app.repositories import ProjectRepository, UserRepository


def create_sample_spring_repo(repo_dir: Path) -> Path:
    if (repo_dir / ".git").exists():
        return repo_dir
    repo_dir.mkdir(parents=True, exist_ok=True)
    (repo_dir / "src/main/java/com/example/orders").mkdir(parents=True, exist_ok=True)
    (repo_dir / "src/test/java/com/example/orders").mkdir(parents=True, exist_ok=True)

    (repo_dir / "pom.xml").write_text(
        """<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.example</groupId>
  <artifactId>orders-demo</artifactId>
  <version>0.1.0</version>
  <properties>
    <maven.compiler.source>21</maven.compiler.source>
    <maven.compiler.target>21</maven.compiler.target>
  </properties>
</project>
""",
        encoding="utf-8",
    )

    (repo_dir / "src/main/java/com/example/orders/OrderService.java").write_text(
        """package com.example.orders;

public class OrderService {
    public String createOrder(String buyerId, String cartOwnerId) {
        return "ORDER_CREATED";
    }
}
""",
        encoding="utf-8",
    )

    (repo_dir / "src/test/java/com/example/orders/OrderServiceTest.java").write_text(
        """package com.example.orders;

public class OrderServiceTest {
    public void shouldCreateOrderForOwner() {
        OrderService svc = new OrderService();
        String res = svc.createOrder("u1", "u1");
        if (!"ORDER_CREATED".equals(res)) {
            throw new AssertionError("Expected ORDER_CREATED");
        }
    }
}
""",
        encoding="utf-8",
    )

    subprocess.run(["git", "init", "-b", "main"], cwd=str(repo_dir), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "demo@ai-mas.local"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "config", "user.name", "Demo Seed"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "add", "-A"], cwd=str(repo_dir), check=True)
    subprocess.run(["git", "commit", "-m", "chore: initial sample spring order service"], cwd=str(repo_dir), check=True, capture_output=True)
    return repo_dir


def main() -> None:
    init_db()
    sample_repo = create_sample_spring_repo(ROOT / "workspaces" / "_sample-orders-repo")

    db = SessionLocal()
    try:
        users = UserRepository(db)
        projects = ProjectRepository(db)

        demo_email = "reviewer@example.com"
        user = users.get_by_email(demo_email)
        if not user:
            user = users.create(
                email=demo_email,
                password_hash=hash_password("demo12345"),
                full_name="Demo Reviewer",
                role="reviewer",
            )

        existing = [p for p in projects.list_all() if p.name == "Orders Demo (Spring Boot)"]
        if not existing:
            project = projects.create(
                owner_id=user.id,
                name="Orders Demo (Spring Boot)",
                repo_url=str(sample_repo),
                default_branch="main",
                language="java",
                framework="spring-boot",
                summary="Sample OrderService repository for validating buyer cart ownership and order creation.",
                glossary="Buyer: authenticated customer; Cart: shopping cart owned by a buyerId.",
                settings_json={"max_changed_files": 5},
            )
            print(f"Seeded demo project id={project.id}, repo={sample_repo}")
        else:
            print(f"Demo project already exists id={existing[0].id}")
        print(f"Demo login: {demo_email} / demo12345")
    finally:
        db.close()


if __name__ == "__main__":
    main()
