from flask import flash, redirect, render_template, request, session, url_for
from sqlalchemy.orm import joinedload, selectinload

from app import db
from app.users.models import User

from . import post_bp
from .forms import DeletePostForm, PostForm
from .models import CATEGORIES, Post, Tag


def session_user_id():
    """id користувача з БД, ім'я якого збережене в сесії (0, якщо такого немає)."""
    username = session.get("username")
    if not username:
        return 0
    user = db.session.scalar(db.select(User).filter_by(username=username))
    return user.id if user else 0


def selected_tags(form):
    """Об'єкти Tag за id, вибраними в мультиселекті."""
    if not form.tags.data:
        return []
    return db.session.scalars(db.select(Tag).where(Tag.id.in_(form.tags.data))).all()


@post_bp.context_processor
def inject_categories():
    return {"post_categories": dict(CATEGORIES)}


@post_bp.route("/")
@post_bp.route("")
def list_posts():
    """Усі видимі (активні) пости, від найновіших до найстаріших."""
    stmt = (
        db.select(Post)
        .where(Post.is_active.is_(True))
        .order_by(Post.posted.desc())
        # Оптимізація: автори одним JOIN, теги одним додатковим SELECT ... IN (...)
        .options(joinedload(Post.user), selectinload(Post.tags))
    )
    posts = db.session.scalars(stmt).all()
    hidden = db.session.scalar(
        db.select(db.func.count()).select_from(Post).where(Post.is_active.is_(False))
    )
    return render_template("posts/posts.html", title="Пости", posts=posts, hidden=hidden)


@post_bp.route("/<int:id>")
def detail_post(id):
    post = db.get_or_404(Post, id)
    return render_template("posts/detail_post.html", title=post.title, post=post)


@post_bp.route("/create", methods=["GET", "POST"])
def create_post():
    form = PostForm()
    if request.method == "GET":
        form.author_id.data = session_user_id()  # за замовчуванням автор — користувач із сесії

    if form.validate_on_submit():
        post = Post(
            title=form.title.data.strip(),
            content=form.content.data.strip(),
            is_active=form.is_active.data,
            posted=form.publish_date.data,
            category=form.category.data,
            user_id=form.author_id.data or None,  # 0 = Anonymous -> NULL у БД
            tags=selected_tags(form),
        )
        db.session.add(post)
        db.session.commit()
        flash(f"Пост «{post.title}» додано.", "success")
        return redirect(url_for("posts.detail_post", id=post.id))

    if request.method == "POST":
        flash("Пост не збережено: виправте помилки у формі.", "danger")

    return render_template("posts/add_post.html", title="Новий пост", form=form)


@post_bp.route("/<int:id>/update", methods=["GET", "POST"])
def update_post(id):
    post = db.get_or_404(Post, id)
    form = PostForm(obj=post)  # заповнює title, content, is_active, category з об'єкта post

    if request.method == "GET":
        # Поля форми, що не збігаються з атрибутами моделі, заповнюємо вручну.
        # Лише для GET: при POST тут уже значення, які ввів користувач.
        form.publish_date.data = post.posted
        form.author_id.data = post.user_id or 0
        form.tags.data = [tag.id for tag in post.tags]

    if form.validate_on_submit():
        # populate_obj тут не підходить: він записав би в post.tags список чисел,
        # а зв'язок чекає об'єкти Tag. Тому поля переносимо явно.
        post.title = form.title.data.strip()
        post.content = form.content.data.strip()
        post.is_active = form.is_active.data
        post.category = form.category.data
        post.posted = form.publish_date.data
        post.user_id = form.author_id.data or None
        post.tags = selected_tags(form)
        db.session.commit()
        flash(f"Пост «{post.title}» оновлено.", "success")
        return redirect(url_for("posts.detail_post", id=post.id))

    if request.method == "POST":
        flash("Зміни не збережено: виправте помилки у формі.", "danger")

    return render_template("posts/add_post.html", title="Редагування поста", form=form, post=post)


@post_bp.route("/<int:id>/delete", methods=["GET", "POST"])
def delete_post(id):
    post = db.get_or_404(Post, id)
    form = DeletePostForm()

    if form.validate_on_submit():            # лише POST з правильним CSRF-токеном
        db.session.delete(post)
        db.session.commit()
        flash(f"Пост «{post.title}» видалено.", "success")
        return redirect(url_for("posts.list_posts"))

    return render_template("posts/delete_confirm.html", title="Видалення поста", post=post, form=form)
