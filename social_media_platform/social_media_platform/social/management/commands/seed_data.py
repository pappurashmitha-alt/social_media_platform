import random
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from social.models import Comment, Follow, Like, Post, Profile

User = get_user_model()
ASSETS = Path(settings.BASE_DIR) / "seed_assets"
PASSWORD = "Pass@1234"

# username, first, last, bio, location, website, avatar #, cover #
USERS = [
    ("aarav_sharma", "Aarav", "Sharma", "Street & landscape photographer. Chasing golden hour across the Deccan.", "Hyderabad, India", "https://aarav.example.com", 1, 6),
    ("priya_reddy", "Priya", "Reddy", "Product designer. I sketch interfaces and drink too much filter coffee.", "Warangal, India", "https://priya.example.com", 2, 3),
    ("rohan_verma", "Rohan", "Verma", "Full-stack developer. Python, Django and a growing side-project graveyard.", "Bengaluru, India", "https://github.com", 3, 1),
    ("ananya_iyer", "Ananya", "Iyer", "Travel writer. 31 countries, one overpacked backpack.", "Chennai, India", "", 4, 2),
    ("karthik_nair", "Karthik", "Nair", "Home cook and weekend food explorer. Ask me about Kerala fish curry.", "Kochi, India", "", 5, 5),
    ("sneha_patel", "Sneha", "Patel", "Strength coach. Small habits, big results.", "Ahmedabad, India", "https://sneha.example.com", 6, 4),
    ("vikram_singh", "Vikram", "Singh", "Founder building tools for small businesses. Learning in public.", "New Delhi, India", "https://vikram.example.com", 7, 1),
    ("meera_joshi", "Meera", "Joshi", "Reader, tea drinker, occasional poet. Currently on book 41 of the year.", "Pune, India", "", 8, 3),
    ("arjun_rao", "Arjun", "Rao", "Guitarist and music producer. Lo-fi beats from a tiny studio.", "Hyderabad, India", "https://arjun.example.com", 9, 5),
    ("divya_menon", "Divya", "Menon", "Data scientist turning messy spreadsheets into stories.", "Bengaluru, India", "https://divya.example.com", 10, 4),
    ("rahul_gupta", "Rahul", "Gupta", "Cricket tragic. Mumbai local train philosopher.", "Mumbai, India", "", 11, 6),
    ("ishita_das", "Ishita", "Das", "Illustrator. Drawing the quiet moments between big ones.", "Kolkata, India", "https://ishita.example.com", 12, 2),
]

# author, text, image, days ago, hour offset
POSTS = [
    ("aarav_sharma", "Woke up at 4:30 for this one and it was worth every minute. The light only stays like this for about six minutes. #goldenhour #photography", "sunset_peaks", 0, 3),
    ("aarav_sharma", "Fog rolling through the valley this morning. Shot it handheld because I forgot my tripod, and I'm weirdly happy with how it turned out. #landscape", "misty_peaks", 4, 5),
    ("aarav_sharma", "Tip for beginners: stop chasing gear. Learn to see light first. A decent camera in good light beats the best camera in boring light.", None, 9, 2),
    ("priya_reddy", "Finished the new onboarding flow today. Cut it from 7 screens to 3 and completion went up 28%. Fewer steps, clearer words. #design #ux", "bauhaus_one", 1, 4),
    ("priya_reddy", "Hot take: a good empty state is the most underrated part of any product. It's the first thing a new user actually reads.", None, 3, 6),
    ("priya_reddy", "Colour palette study for a side project. Warm neutrals with one loud accent is my new favourite recipe. #uidesign", "bauhaus_three", 8, 1),
    ("rohan_verma", "Shipped a Django project with a full auth system, REST endpoints and a clean admin in a weekend. Boring tech wins again. #django #python", None, 0, 7),
    ("rohan_verma", "Late-night debugging view from the window. The bug was a missing comma. It's always a missing comma. #coding", "city_night", 2, 9),
    ("rohan_verma", "Reminder: write the test before you close the laptop. Future you will be grateful at 9 AM.", None, 6, 3),
    ("ananya_iyer", "Three weeks, one train, zero plans. Sometimes the best itinerary is the one you throw away. #travel", "desert_dunes", 1, 8),
    ("ananya_iyer", "Slow travel rule #1: stay long enough to find your favourite chai stall. Rule #2: go back every morning.", None, 5, 4),
    ("ananya_iyer", "Sunrise from the last day of the trek. My legs hurt and I would do it all again. #trekking #mountains", "alpine_dusk", 10, 6),
    ("karthik_nair", "Sunday experiment: coconut milk fish curry with raw mango. Tangy, creamy, and gone in ten minutes. Recipe thread coming soon. #food #homecooking", "autumn_forest", 2, 2),
    ("karthik_nair", "The secret to a good sambar is patience and roasting your own spice mix. No shortcuts here.", None, 7, 5),
    ("sneha_patel", "Consistency beats intensity. Thirty minutes, four days a week, for a whole year will change more than any crash plan. #fitness", None, 1, 1),
    ("sneha_patel", "Morning run by the lake. Quiet roads, cool air, and a playlist that gets me through the last kilometre. #running", "ocean_teal", 4, 3),
    ("vikram_singh", "We just crossed 500 paying customers. A year ago this was a spreadsheet and a lot of hope. Thank you to everyone who believed early. #startup", None, 0, 5),
    ("vikram_singh", "Lesson from year one: talk to customers every single week. Not surveys. Actual conversations. #buildinpublic", None, 3, 3),
    ("vikram_singh", "City never sleeps and neither does the roadmap. Big announcement next week. Stay tuned.", "city_neon", 6, 8),
    ("meera_joshi", "Finished a book that I'm still thinking about three days later. Those are the ones worth recommending. What are you reading this week? #books", None, 0, 9),
    ("meera_joshi", "Rainy afternoon, ginger tea, and a stack of unread paperbacks. This is the whole plan.", "hills_dawn", 5, 2),
    ("meera_joshi", "A reading list for slow weekends: short novels, long walks, no phone. #reading", None, 11, 4),
    ("arjun_rao", "New lo-fi loop just landed. Recorded the guitar in one take at midnight, then spent three days on the drums. #music #lofi", "aurora_two", 1, 6),
    ("arjun_rao", "Pro tip: record the mistakes too. Half my favourite tracks started as a wrong note I decided to keep.", None, 4, 7),
    ("arjun_rao", "Studio corner is finally done. Small space, big sound. #homestudio", "space_nebula", 9, 1),
    ("divya_menon", "A dashboard nobody reads is just decoration. Start with the decision, then work backwards to the chart. #datascience #analytics", None, 2, 4),
    ("divya_menon", "Cleaned a 2 GB dataset today and found out the 'date' column had seven different formats. Data work is mostly detective work.", None, 5, 6),
    ("divya_menon", "Visualising customer cohorts as a landscape. Peaks are retention, valleys are churn. #dataviz", "soft_hills", 8, 3),
    ("rahul_gupta", "Nothing beats a close finish on a Sunday evening. My heart rate is not built for this sport. #cricket", None, 0, 2),
    ("rahul_gupta", "Mumbai at dawn from the sea link. The city is almost peaceful for about twenty minutes. #mumbai", "city_dawn", 3, 7),
    ("rahul_gupta", "Rule of the local train: stand where you want to get off, not where you are. Life advice disguised as commuting.", None, 7, 1),
    ("ishita_das", "Finished a new illustration series about quiet mornings. Pastel skies, tiny figures, big feelings. #illustration #art", "aurora_one", 1, 3),
    ("ishita_das", "Practising geometric compositions this week. Circles, arcs, and a lot of patience. #bauhaus", "bauhaus_two", 5, 5),
    ("ishita_das", "Pine forest study in gouache. Green is the hardest colour to get right and I refuse to give up. #gouache", "pine_forest", 8, 8),
    ("aarav_sharma", "Cosmic detour: spent a weekend learning astrophotography. Still no planet rings like this one, but I'm getting closer. #astro", "space_planet", 12, 2),
    ("priya_reddy", "Weekend sketch walk by the water. Drawing from life resets my brain better than any app. #sketching", "ocean_waves", 12, 6),
    ("ananya_iyer", "Autumn in the hills feels like a different country every week. Packing light for the next one. #wanderlust", "pine_forest", 13, 4),
]

COMMENTS = [
    "This is stunning. The colours are unreal.",
    "Love this! Thanks for sharing.",
    "Needed to hear this today.",
    "Such a good point. Saving this one.",
    "Congratulations, well deserved!",
    "This made my morning.",
    "Okay, now I want to try this too.",
    "Beautifully done. What did you use?",
    "100% agree with this.",
    "Great composition. The light is perfect.",
    "Following for more of this.",
    "Can you share more details?",
    "This is the kind of content I come here for.",
    "Wow. Just wow.",
    "Honestly the best thing I've seen all week.",
    "Well said. Simple and true.",
    "Absolutely love the vibe here.",
    "Bookmarking this for later.",
]


class Command(BaseCommand):
    help = "Creates sample users, posts, follows, likes and comments (with images)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing sample users first.")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            User.objects.filter(is_superuser=False).delete()
            self.stdout.write("Removed existing non-admin users and their data.")
        if User.objects.filter(username=USERS[0][0]).exists():
            self.stdout.write(self.style.WARNING("Sample data already exists. Use --reset to recreate it."))
            return

        rng = random.Random(7)
        now = timezone.now()
        users = {}

        for username, first, last, bio, location, website, av, cv in USERS:
            user = User.objects.create_user(username=username, first_name=first, last_name=last,
                                            email=f"{username}@example.com", password=PASSWORD)
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.bio, profile.location, profile.website = bio, location, website
            with open(ASSETS / "avatars" / f"avatar_{av:02d}.jpg", "rb") as fh:
                profile.avatar.save(f"{username}.jpg", File(fh), save=False)
            with open(ASSETS / "covers" / f"cover_{cv:02d}.jpg", "rb") as fh:
                profile.cover.save(f"{username}_cover.jpg", File(fh), save=False)
            profile.save()
            users[username] = user

        everyone = list(users.values())

        # follows: everyone follows 5-9 others; first few users are a bit more popular
        for user in everyone:
            others = [u for u in everyone if u != user]
            weights = [3 if u.username in ("aarav_sharma", "priya_reddy", "rohan_verma") else 1 for u in others]
            chosen = set()
            target = rng.randint(5, 9)
            while len(chosen) < target:
                chosen.add(rng.choices(others, weights)[0])
            Follow.objects.bulk_create([Follow(follower=user, following=o) for o in chosen])

        # posts
        posts = []
        for username, text, image, days, hours in POSTS:
            post = Post(author=users[username], content=text)
            if image:
                with open(ASSETS / "posts" / f"{image}.jpg", "rb") as fh:
                    post.image.save(f"{image}.jpg", File(fh), save=False)
            post.save()
            stamp = now - timedelta(days=days, hours=hours, minutes=rng.randint(0, 59))
            Post.objects.filter(pk=post.pk).update(created_at=stamp, updated_at=stamp)
            post.created_at = stamp
            posts.append(post)

        # likes and comments
        for post in posts:
            likers = rng.sample(everyone, rng.randint(2, 10))
            Like.objects.bulk_create([Like(user=u, post=post) for u in likers if u != post.author])
            for commenter in rng.sample(everyone, rng.randint(0, 4)):
                comment = Comment.objects.create(post=post, author=commenter, text=rng.choice(COMMENTS))
                when = post.created_at + timedelta(minutes=rng.randint(5, 600))
                Comment.objects.filter(pk=comment.pk).update(created_at=min(when, now))

        if not User.objects.filter(is_superuser=True).exists():
            User.objects.create_superuser("admin", "admin@example.com", "admin12345")
            self.stdout.write("Created admin user:  admin / admin12345")

        if not authenticate(None, username=USERS[1][0], password=PASSWORD):
            self.stdout.write(self.style.ERROR("Warning: sample login test failed. Run: python manage.py check_login --fix"))
        self.stdout.write(self.style.SUCCESS(
            f"Created {len(users)} users, {len(posts)} posts, {Follow.objects.count()} follows, "
            f"{Like.objects.count()} likes and {Comment.objects.count()} comments."))
        self.stdout.write(f"Log in with any username (for example priya_reddy) and password: {PASSWORD}")
