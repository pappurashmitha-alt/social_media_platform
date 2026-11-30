from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Exists, OuterRef, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CommentForm, PostForm, ProfileForm, RegisterForm, UserUpdateForm
from .models import Comment, Follow, Like, Post, Profile

User = get_user_model()


# ----------------------------------------------------------------- helpers
def is_ajax(request):
    return request.headers.get("x-requested-with") == "XMLHttpRequest"


def get_profile(user):
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


def annotate_posts(queryset, user):
    """Attach like/comment counts and whether `user` has liked each post."""
    return (
        queryset.select_related("author", "author__profile")
        .annotate(
            like_count=Count("likes", distinct=True),
            comment_count=Count("comments", distinct=True),
            liked=Exists(Like.objects.filter(post=OuterRef("pk"), user=user)),
        )
    )


def paginate(request, queryset, per_page=8):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


def redirect_back(request, fallback, *args):
    target = request.POST.get("next", "")
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()},
                                                  require_https=request.is_secure()):
        return redirect(target)
    return redirect(fallback, *args)


def people_queryset(request, q=""):
    users = (
        User.objects.filter(is_active=True, is_superuser=False)
        .select_related("profile")
        .annotate(followers_count=Count("followers_set", distinct=True))
    )
    if q:
        users = users.filter(Q(username__icontains=q) | Q(first_name__icontains=q)
                             | Q(last_name__icontains=q) | Q(profile__bio__icontains=q))
    return users


# -------------------------------------------------------------------- auth
def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome to Orbit, {user.first_name}! Follow a few people to fill your feed.")
        return redirect("people")
    return render(request, "social/register.html", {"form": form})


# -------------------------------------------------------------------- feed
@login_required
def home(request):
    following = Follow.objects.filter(follower=request.user).values_list("following_id", flat=True)
    posts = annotate_posts(
        Post.objects.filter(Q(author=request.user) | Q(author_id__in=following)), request.user)
    return render(request, "social/home.html", {"page_obj": paginate(request, posts), "form": PostForm()})


@login_required
def explore(request):
    q = request.GET.get("q", "").strip()
    posts = Post.objects.all()
    matched_people = []
    if q:
        posts = posts.filter(Q(content__icontains=q) | Q(author__username__icontains=q)
                             | Q(author__first_name__icontains=q) | Q(author__last_name__icontains=q))
        matched_people = people_queryset(request, q).order_by("-followers_count")[:4]
    posts = annotate_posts(posts, request.user)
    return render(request, "social/explore.html", {
        "page_obj": paginate(request, posts), "q": q, "matched_people": matched_people,
        "querystring": urlencode({"q": q}) + "&" if q else "",
    })


@login_required
def people(request):
    q = request.GET.get("q", "").strip()
    users = people_queryset(request, q).exclude(pk=request.user.pk).order_by("-followers_count", "username")
    return render(request, "social/people.html", {
        "page_obj": paginate(request, users, 12), "q": q,
        "querystring": urlencode({"q": q}) + "&" if q else "",
    })


# ------------------------------------------------------------------- posts
@login_required
def post_create(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        messages.success(request, "Posted.")
        return redirect("home")
    return render(request, "social/post_form.html", {"form": form, "post": None})


@login_required
def post_detail(request, pk):
    post = get_object_or_404(annotate_posts(Post.objects.all(), request.user), pk=pk)
    comments = post.comments.select_related("author", "author__profile")
    return render(request, "social/post_detail.html", {
        "post": post, "comments": comments, "comment_form": CommentForm()})


@login_required
def post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk, author=request.user)
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Post updated.")
        return redirect("post_detail", pk=post.pk)
    return render(request, "social/post_form.html", {"form": form, "post": post})


@login_required
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk, author=request.user)
    if request.method == "POST":
        post.delete()
        messages.success(request, "Post deleted.")
        return redirect("profile", username=request.user.username)
    return render(request, "social/post_confirm_delete.html", {"post": post})


@login_required
@require_POST
def like_toggle(request, pk):
    post = get_object_or_404(Post, pk=pk)
    like, created = Like.objects.get_or_create(user=request.user, post=post)
    if not created:
        like.delete()
    if is_ajax(request):
        return JsonResponse({"liked": created, "count": post.likes.count()})
    return redirect_back(request, "post_detail", post.pk)


@login_required
@require_POST
def comment_add(request, pk):
    post = get_object_or_404(Post, pk=pk)
    form = CommentForm(request.POST)
    if form.is_valid() and form.cleaned_data["text"].strip():
        comment = form.save(commit=False)
        comment.post, comment.author = post, request.user
        comment.text = comment.text.strip()
        comment.save()
        messages.success(request, "Comment added.")
    else:
        messages.error(request, "Write a comment first (up to 300 characters).")
    return redirect(f"{reverse('post_detail', args=[post.pk])}#comments")


@login_required
@require_POST
def comment_delete(request, pk):
    comment = get_object_or_404(Comment.objects.select_related("post"), pk=pk)
    if request.user not in (comment.author, comment.post.author):
        messages.error(request, "You can only delete your own comments.")
    else:
        comment.delete()
        messages.success(request, "Comment deleted.")
    return redirect(f"{reverse('post_detail', args=[comment.post_id])}#comments")


# ---------------------------------------------------------------- profiles
@login_required
def profile(request, username):
    profile_user = get_object_or_404(User.objects.select_related("profile"), username=username)
    tab = request.GET.get("tab", "posts")
    posts = annotate_posts(profile_user.posts.all(), request.user)
    if tab == "photos":
        posts = posts.exclude(image="")
    return render(request, "social/profile.html", {
        "profile_user": profile_user, "tab": tab,
        "page_obj": paginate(request, posts, 9 if tab == "photos" else 8),
        "posts_count": profile_user.posts.count(),
        "followers_count": Follow.objects.filter(following=profile_user).count(),
        "following_count": Follow.objects.filter(follower=profile_user).count(),
    })


@login_required
def edit_profile(request):
    profile_obj = get_profile(request.user)
    if request.method == "POST":
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileForm(request.POST, request.FILES, instance=profile_obj)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Profile updated.")
            return redirect("profile", username=request.user.username)
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileForm(instance=profile_obj)
    return render(request, "social/edit_profile.html", {
        "user_form": user_form, "profile_form": profile_form, "profile_obj": profile_obj})


@login_required
@require_POST
def follow_toggle(request, username):
    target = get_object_or_404(User, username=username)
    if target == request.user:
        if is_ajax(request):
            return JsonResponse({"error": "You can't follow yourself."}, status=400)
        messages.error(request, "You can't follow yourself.")
        return redirect("profile", username=username)
    relation, created = Follow.objects.get_or_create(follower=request.user, following=target)
    if not created:
        relation.delete()
    if is_ajax(request):
        return JsonResponse({"following": created,
                             "followers_count": Follow.objects.filter(following=target).count()})
    return redirect_back(request, "profile", username)


def _follow_list(request, username, kind):
    profile_user = get_object_or_404(User.objects.select_related("profile"), username=username)
    if kind == "followers":
        users = User.objects.filter(following_set__following=profile_user)
    else:
        users = User.objects.filter(followers_set__follower=profile_user)
    users = users.select_related("profile").order_by("username")
    return render(request, "social/follow_list.html", {
        "profile_user": profile_user, "kind": kind, "page_obj": paginate(request, users, 20),
        "followers_count": Follow.objects.filter(following=profile_user).count(),
        "following_count": Follow.objects.filter(follower=profile_user).count(),
    })


@login_required
def followers(request, username):
    return _follow_list(request, username, "followers")


@login_required
def following(request, username):
    return _follow_list(request, username, "following")
