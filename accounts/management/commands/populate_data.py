import random
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from accounts.models import Profile
from connection.models import Link
from normal_feed.models import NormalPost
from business_feed.models import BusinessPost
from learn_feed.models import KnowledgePost, Answer
from entertainment_feed.models import MediaPost
from live_feed.models import LiveSession

class Command(BaseCommand):
    help = 'Populates the database with test data'

    def handle(self, *args, **kwargs):
        self.stdout.write('Creating test data...')

        # 1. Users & Profiles
        users_data = [
            ('alex_dev', 'Alex Chen', 'Software Engineer building the future.', 'profile_pictures/alex.jpg'),
            ('sarah_design', 'Sarah Jones', 'UI/UX Designer | Digital Artist', 'profile_pictures/sarah.jpg'),
            ('mike_biz', 'Mike Ross', 'Startup Founder & Investor', 'profile_pictures/mike.jpg'),
            ('emily_edu', 'Emily White', 'Science Teacher & Life Long Learner', 'profile_pictures/emily.jpg'),
            ('chris_stream', 'Chris Green', 'Content Creator | Live Streamer', 'profile_pictures/chris.jpg'),
        ]

        users = []
        for username, full_name, bio, pic in users_data:
            user, created = User.objects.get_or_create(username=username, email=f'{username}@example.com')
            if created:
                user.set_password('password123')
                first, last = full_name.split(' ')
                user.first_name = first
                user.last_name = last
                user.save()
                
                # Profile
                Profile.objects.update_or_create(
                    user=user,
                    defaults={'bios': bio, 'location': 'San Francisco, CA'}
                )
                self.stdout.write(f'Created user: {username}')
            users.append(user)

        # 2. Connections (Links)
        # Alex links with everyone
        main_user = users[0]
        for friend in users[1:]:
            Link.objects.get_or_create(sender=main_user, receiver=friend, status='accepted')
        
        # 3. Normal Feed Posts
        social_content = [
            "Just finished a marathon coding session! 🚀 #devlife",
            "Loving the new Mososi platform interface. So clean!",
            "Anyone up for coffee downtown?",
            "The sunset today was absolutely breathtaking.",
            "Working on a secret project. Stay tuned!"
        ]
        for _ in range(10):
            post = NormalPost.objects.create(
                author=random.choice(users),
                content=random.choice(social_content)
            )
            # Add random likes
            for _ in range(random.randint(1, 5)):
                post.likes.add(random.choice(users))

        # 4. Business Feed
        biz_titles = ["Looking for Co-Founder", "Senior React Dev Needed", "Seed Investment Open", "Marketing Partnership"]
        for i, title in enumerate(biz_titles):
            BusinessPost.objects.create(
                author=users[i % len(users)],
                title=title,
                description="We are scaling up and need passionate individuals to join our mission. Remote friendly!",
                industry="Technology",
                opportunity_type=random.choice(['hiring', 'partnership', 'investment']),
                is_collaboration_open=True
            )

        # 5. Learn Feed
        questions = [
            ("How does Quantum Computing actually work?", "Physics"),
            ("Best resources for learning Rust in 2026?", "Technology"),
            ("Tips for effective remote team management?", "Business")
        ]
        for q, topic in questions:
            post = KnowledgePost.objects.create(
                author=random.choice(users),
                question=q,
                context_details="I've been reading about this but need a simpler explanation.",
                topic=topic
            )
            # Add answers
            Answer.objects.create(post=post, author=random.choice(users), content="Great question! Here is my take...")

        # 6. Live Feed
        LiveSession.objects.create(
            host=users[-1], # Chris Stream
            title="Late Night Gaming & Chill",
            is_active=True
        )
        LiveSession.objects.create(
            host=users[1], # Sarah Design
            title="UI Design Workshop - Live Review",
            is_active=True
        )

        self.stdout.write(self.style.SUCCESS('Successfully populated database!'))
