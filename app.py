import datetime
import random
import re
import string

from flask import Flask, jsonify, request, render_template
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

# SQLite file in the same folder
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///mindmap.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# -----------------------------
# Models
# -----------------------------

class Topic(db.Model):
    __tablename__ = "topics"
    id = db.Column(db.String(64), primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    group = db.Column(db.String(40), nullable=False, default="idea")
    val = db.Column(db.Integer, nullable=False, default=4)
    color = db.Column(db.String(16), nullable=True)  # hex color like "#60a5fa"
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    updated_at = db.Column(
        db.DateTime,
        default=datetime.datetime.utcnow,
        onupdate=datetime.datetime.utcnow,
    )

    article = db.relationship(
        "Article",
        backref="topic",
        uselist=False,
        cascade="all, delete-orphan",
    )

    outgoing_relations = db.relationship(
        "Relation",
        foreign_keys="Relation.source_id",
        backref="source",
        cascade="all, delete-orphan",
    )

    incoming_relations = db.relationship(
        "Relation",
        foreign_keys="Relation.target_id",
        backref="target",
        cascade="all, delete-orphan",
    )



class Article(db.Model):
    __tablename__ = "articles"
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.String(64), db.ForeignKey("topics.id"), unique=True, nullable=False)
    markdown = db.Column(db.Text, default="")
    updated_at = db.Column(
        db.DateTime,
        default=datetime.datetime.utcnow,
        onupdate=datetime.datetime.utcnow,
    )


class Relation(db.Model):
    __tablename__ = "relations"
    id = db.Column(db.Integer, primary_key=True)
    source_id = db.Column(db.String(64), db.ForeignKey("topics.id"), nullable=False)
    target_id = db.Column(db.String(64), db.ForeignKey("topics.id"), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("source_id", "target_id", name="uniq_relation_pair"),
    )


# -----------------------------
# Default data for seeding
# -----------------------------

DEFAULT_TOPICS = [
    {"id": "core", "name": "Tames Core", "group": "self", "val": 13},
    {"id": "physics", "name": "Physics", "group": "science", "val": 8},
    {"id": "ai_gan", "name": "AI & GANs", "group": "ai", "val": 9},
    {"id": "lumineth", "name": "Lumineth", "group": "ai", "val": 7},
    {"id": "web_kvis", "name": "KVIS-SC Web", "group": "dev", "val": 6},
    {"id": "portfolio", "name": "Portfolio / Kaobook", "group": "dev", "val": 5},
    {"id": "photography", "name": "Photography", "group": "art", "val": 5},
    {"id": "minecraft", "name": "Minecraft / Servers", "group": "play", "val": 4},
    {"id": "flight_sim", "name": "Flight Sim", "group": "play", "val": 4},
    {"id": "growth", "name": "Personal Growth", "group": "growth", "val": 7},
    {"id": "competition", "name": "Competitions / Olympiad", "group": "science", "val": 7},
]

DEFAULT_RELATIONS = [
    {"source": "core", "target": "physics"},
    {"source": "core", "target": "ai_gan"},
    {"source": "core", "target": "lumineth"},
    {"source": "core", "target": "web_kvis"},
    {"source": "core", "target": "portfolio"},
    {"source": "core", "target": "photography"},
    {"source": "core", "target": "minecraft"},
    {"source": "core", "target": "flight_sim"},
    {"source": "core", "target": "growth"},
    {"source": "core", "target": "competition"},
    {"source": "ai_gan", "target": "lumineth"},
    {"source": "ai_gan", "target": "competition"},
    {"source": "web_kvis", "target": "portfolio"},
    {"source": "photography", "target": "portfolio"},
    {"source": "growth", "target": "competition"},
    {"source": "minecraft", "target": "flight_sim"},
]

DEFAULT_ARTICLES = {
    "core": """# Welcome to my brain

This graph is a living map of how I think and what I work on. Each glowing node on the left is one cluster of my mind.

Use this space to write:

- Big picture philosophy about why you learn and build  
- How physics, AI, and real life connect in your head  
- Any meta reflection about how you think  

You can structure this page like a table of contents to other topics.
""",
    "physics": """# Physics

Why I enjoy physics:

- Curiosity about how reality works at every scale  
- Joy from solving tricky problems and seeing the math match the world  
- The feeling when a weird setup suddenly becomes a clean equation  

Ideas you can log here:

- Notes from IPST camps and Olympiad training  
- Concepts that blew your mind recently  
- Problems you want to revisit or explain clearly to future you  
""",
    "ai_gan": """# AI and GANs

This node can be the hub for all synthetic speech, GAN papers, and ideas you want to try.

Suggested sections:

## Current research direction

- Multi generator GAN ideas  
- Discriminator architectures you like  
- Datasets and benchmarks you care about  

## Things to try next

- Weird losses you want to test  
- New ways to visualize latent space and anomalies  
- Experiments you want to run on the cluster  
""",
    "lumineth": """# Lumineth

Smart assistive system for visually impaired people. Use this page as a mini lab notebook for that project.

Suggested headings:

- Problem definition and real world stories that motivated the project  
- Hardware stack and pain points  
- AI models and key technical tricks  
- User testing notes and feedback  
- Future versions and crazy ideas  
""",
    "web_kvis": """# KVIS Student Council Website

You can document:

- Architecture of the site and why you chose it  
- Stories about leading the IT team and solving conflicts  
- Features you still want to build  
- Lessons about real world software vs nice toy projects  
""",
    "portfolio": """# Portfolio and Kaobook

Use this for:

- Notes about your online portfolio layout and sections  
- Key stories you want to highlight in applications  
- Structure of your Kaobook and ideas for new chapters  
""",
    "photography": """# Photography

Space for:

- Your favorite shoots and why they matter  
- What you have learned about light, framing, and color  
- How photography connects to your science side  
- Ideas for future projects and photo essays  
""",
    "minecraft": """# Minecraft and Servers

Ideas:

- Server setups you have run and what went wrong  
- Redstone or command block tricks you love  
- How Minecraft became a sandbox for your engineering brain  
""",
    "flight_sim": """# Flight Simulation

- Favorite routes you have flown  
- Things you have learned about aviation and IFR procedures  
- How sim connects to your sense of control and problem solving  
""",
    "growth": """# Personal Growth

Journaling area for:

- Wins and failures that changed how you think  
- Stories about leadership and teamwork  
- Habits you want to build  
- Reflections before and after big events or competitions  
""",
    "competition": """# Competitions and Olympiad

- Timeline of camps and key milestones  
- Lessons from each stage  
- How competitions shaped your confidence and limits  
""",
}

GROUP_COLORS = {
    "self": "#f97316",
    "science": "#38bdf8",
    "ai": "#a855f7",
    "dev": "#22c55e",
    "art": "#fb7185",
    "play": "#eab308",
    "growth": "#facc15",
    "idea": "#60a5fa",
}

# -----------------------------
# Helpers
# -----------------------------

def slugify(text: str) -> str:
    text = (text or "").lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    text = text.strip("_")
    if not text:
        rand = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
        return f"topic_{rand}"
    return text[:40]


def seed_defaults():
    """Create default topics, relations, and articles if DB empty."""
    if Topic.query.count() > 0:
        return

    # Topics
    for t in DEFAULT_TOPICS:
        topic = Topic(
            id=t["id"],
            name=t["name"],
            group=t["group"],
            val=t["val"],
            color=GROUP_COLORS.get(t["group"], "#60a5fa"),
        )
        db.session.add(topic)


    db.session.commit()

    # Articles
    for topic_id, markdown in DEFAULT_ARTICLES.items():
        topic = Topic.query.get(topic_id)
        if not topic:
            continue
        article = Article(topic_id=topic.id, markdown=markdown)
        db.session.add(article)

    # Relations
    for rel in DEFAULT_RELATIONS:
        if Topic.query.get(rel["source"]) and Topic.query.get(rel["target"]):
            relation = Relation(source_id=rel["source"], target_id=rel["target"])
            db.session.add(relation)

    db.session.commit()


# -----------------------------
# Routes: view
# -----------------------------

@app.route("/")
def index():
    return render_template("index.html")


# -----------------------------
# Routes: API
# -----------------------------

@app.get("/api/graph")
def api_get_graph():
    topics = Topic.query.all()
    relations = Relation.query.all()

    nodes = [
        {
            "id": t.id,
            "name": t.name,
            "group": t.group,
            "val": t.val,
            "color": t.color,
        }
        for t in topics
    ]

    links = [
        {
            "id": r.id,
            "source": r.source_id,
            "target": r.target_id,
        }
        for r in relations
    ]

    return jsonify({"nodes": nodes, "links": links})



@app.get("/api/article/<topic_id>")
def api_get_article(topic_id):
    topic = Topic.query.get_or_404(topic_id)
    markdown = ""
    if topic.article:
        markdown = topic.article.markdown or ""
    return jsonify(
        {
            "topic_id": topic.id,
            "name": topic.name,
            "markdown": markdown,
        }
    )


@app.post("/api/article/<topic_id>")
def api_save_article(topic_id):
    topic = Topic.query.get_or_404(topic_id)
    data = request.get_json(silent=True) or {}
    markdown = data.get("markdown", "")

    if topic.article:
        topic.article.markdown = markdown
    else:
        article = Article(topic_id=topic.id, markdown=markdown)
        db.session.add(article)

    db.session.commit()
    return jsonify({"status": "ok", "topic_id": topic.id})


@app.post("/api/topic")
def api_create_topic():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "name required"}), 400

    group = (data.get("group") or "idea").strip() or "idea"
    parent_id = data.get("parent_id")
    val = data.get("val") or 4

    # optional color from client
    color = (data.get("color") or "").strip()
    if not color:
        color = GROUP_COLORS.get(group, "#60a5fa")

    requested_id = data.get("id")
    slug = slugify(requested_id or name)

    base = slug
    counter = 1
    while Topic.query.get(slug) is not None:
        slug = f"{base}_{counter}"
        counter += 1

    topic = Topic(id=slug, name=name, group=group, val=val, color=color)
    db.session.add(topic)

    created_relation = None

    # Optional article content from client
    markdown = data.get("markdown")
    if markdown is not None:
        article = Article(topic_id=slug, markdown=markdown)
        db.session.add(article)

    # Optional parent relation
    if parent_id:
        parent = Topic.query.get(parent_id)
        if parent:
            relation = Relation(source_id=parent.id, target_id=slug)
            db.session.add(relation)
            created_relation = relation

    db.session.commit()

    response = {
        "topic": {
            "id": topic.id,
            "name": topic.name,
            "group": topic.group,
            "val": topic.val,
            "color": topic.color,
        }
    }

    if created_relation:
        response["relation"] = {
            "id": created_relation.id,
            "source": created_relation.source_id,
            "target": created_relation.target_id,
        }

    return jsonify(response), 201

@app.patch("/api/topic/<topic_id>")
def api_update_topic(topic_id):
    topic = Topic.query.get_or_404(topic_id)
    data = request.get_json(silent=True) or {}

    name = data.get("name")
    group = data.get("group")
    val = data.get("val")
    color = data.get("color")

    if name is not None:
        topic.name = name.strip() or topic.name

    if group is not None:
        topic.group = group.strip() or topic.group

    if val is not None:
        try:
            topic.val = int(val)
        except (TypeError, ValueError):
            pass

    if color is not None:
        color = color.strip()
        if color:
            topic.color = color

    db.session.commit()

    return jsonify(
        {
            "id": topic.id,
            "name": topic.name,
            "group": topic.group,
            "val": topic.val,
            "color": topic.color,
        }
    )


@app.delete("/api/topic/<topic_id>")
def api_delete_topic(topic_id):
    topic = Topic.query.get_or_404(topic_id)

    # Optional safety guard so you do not nuke the entire graph by accident
    if topic.id == "core":
        return jsonify({"error": "Cannot delete core topic"}), 400

    db.session.delete(topic)
    db.session.commit()
    return jsonify({"status": "deleted", "topic_id": topic_id})

@app.delete("/api/relation/<int:relation_id>")
def api_delete_relation(relation_id):
    relation = Relation.query.get_or_404(relation_id)
    db.session.delete(relation)
    db.session.commit()
    return jsonify({"status": "deleted", "relation_id": relation_id})


@app.post("/api/relation")
def api_create_relation():
    data = request.get_json(silent=True) or {}
    source_id = data.get("source_id")
    target_id = data.get("target_id")

    if not source_id or not target_id:
        return jsonify({"error": "source_id and target_id required"}), 400

    if source_id == target_id:
        return jsonify({"error": "cannot relate topic to itself"}), 400

    source = Topic.query.get(source_id)
    target = Topic.query.get(target_id)

    if not source or not target:
        return jsonify({"error": "topic not found"}), 404

    existing = Relation.query.filter_by(source_id=source_id, target_id=target_id).first()
    if existing:
        return jsonify(
            {
                "status": "exists",
                "relation": {
                    "id": existing.id,
                    "source": existing.source_id,
                    "target": existing.target_id,
                },
            }
        )

    relation = Relation(source_id=source_id, target_id=target_id)
    db.session.add(relation)
    db.session.commit()

    return jsonify(
        {
            "status": "created",
            "relation": {
                "id": relation.id,
                "source": relation.source_id,
                "target": relation.target_id,
            },
        }
    ), 201


@app.get("/api/export")
def api_export():
    topics = Topic.query.all()
    relations = Relation.query.all()
    articles = Article.query.all()

    nodes = [
        {
            "id": t.id,
            "name": t.name,
            "group": t.group,
            "val": t.val,
            "color": t.color,
            "created_at": t.created_at.isoformat(),
            "updated_at": (t.updated_at.isoformat() if t.updated_at else None),
        }
        for t in topics
    ]


    links = [
        {
            "id": r.id,
            "source": r.source_id,
            "target": r.target_id,
        }
        for r in relations
    ]

    article_map = {a.topic_id: a.markdown for a in articles}

    return jsonify(
        {
            "exported_at": datetime.datetime.utcnow().isoformat(),
            "nodes": nodes,
            "links": links,
            "articles": article_map,
        }
    )


@app.post("/api/reset")
def api_reset():
    Article.query.delete()
    Relation.query.delete()
    Topic.query.delete()
    db.session.commit()
    seed_defaults()
    return jsonify({"status": "reset"})


# -----------------------------
# App startup
# -----------------------------

def bootstrap():
    db.create_all()
    seed_defaults()


if __name__ == "__main__":
    # Create tables and seed defaults once, inside an app context
    with app.app_context():
        bootstrap()

    app.run(debug=True)
