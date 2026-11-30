from django.contrib import admin

from .models import Comment, Follow, Like, Post, Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "location", "website")
    search_fields = ("user__username", "user__first_name", "user__last_name")


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("id", "author", "short_content", "created_at")
    list_filter = ("created_at",)
    search_fields = ("content", "author__username")

    @admin.display(description="Content")
    def short_content(self, obj):
        return obj.content[:60]


admin.site.register(Like)
admin.site.register(Comment)
admin.site.register(Follow)
