"""
python manage.py seed_demo          loads the demo accounts, movies and reviews (same data as Phase 2)
python manage.py seed_demo --reset  deletes all accounts, movies and reviews first, then loads them again

Demo logins: superadmin / Super1234, admin / Admin1234, sara_m / User1234 (nour_admin is a pending admin).
"""
from datetime import date
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from movies.models import Movie
from reviews.models import Review

POSTERS = Path(__file__).resolve().parents[2] / 'seed_posters'

Role, Status = User.Role, User.Status

# username, email, password, role, status
USERS = [
    ('admin', 'admin@reviewbook.com', 'Admin1234', Role.ADMIN, Status.ACTIVE),
    ('sara_m', 'sara@example.com', 'User1234', Role.USER, Status.ACTIVE),
    ('omar_k', 'omar@example.com', 'User1234', Role.USER, Status.ACTIVE),
    ('malak_a', 'malak@example.com', 'User1234', Role.USER, Status.ACTIVE),
    ('user123', 'user123@example.com', 'User1234', Role.USER, Status.ACTIVE),
    ('nour_admin', 'nour@example.com', 'Admin1234', Role.ADMIN, Status.PENDING),
    ('superadmin', 'superadmin@reviewbook.com', 'Super1234', Role.SUPERADMIN, Status.ACTIVE),
]

# title, genre, year, director, description, poster file (or None). All created by "admin".
MOVIES = [
    ('The Breakfast Club', 'Comedy', 1985, 'John Hughes',
     'Five high-school students from different social circles spend a Saturday in detention together. '
     'As the day unfolds, they discover that the labels placed on them do not tell their whole stories.',
     'The breakfast club.jpg'),
    ('10 Things I Hate About You', 'Romance', 1999, 'Gil Junger',
     'At a Seattle high school, a complicated dating rule sets off a chain of unexpected relationships. '
     'What begins as a plan turns into a story about independence, vulnerability, and first love.',
     '10 things i hate about you.jpg'),
    ('The Princess Diaries', 'Family', 2001, 'Garry Marshall',
     'Mia Thermopolis is navigating school and friendships when she learns that she is heir to a royal throne. '
     'Between etiquette lessons and difficult decisions, she has to figure out what kind of person she wants to become.',
     'The Princess Diaries.jpg'),
    ('Tune in for Love', 'Romance', 2019, 'Jung Ji-woo',
     'In 1990s South Korea, Mi-soo and Hyun-woo build a connection that is repeatedly interrupted by circumstances '
     'beyond their control. Across the years, they try to hold on to a love shaped by timing and change.',
     'Tune In For Love.jpg'),
    ('Inception', 'Science Fiction', 2010, 'Christopher Nolan',
     "A thief who steals secrets through dream-sharing technology is offered a chance to have his past erased "
     "in exchange for planting an idea in a target's mind.", None),
    ('Arrival', 'Science Fiction', 2016, 'Denis Villeneuve',
     'A linguist is recruited by the military to communicate with alien visitors whose arrival has set the whole world on edge.', None),
    ('Parasite', 'Thriller', 2019, 'Bong Joon-ho',
     'A poor family schemes its way into the lives of a wealthy household, with consequences nobody saw coming.', None),
    ('Gone Girl', 'Thriller', 2014, 'David Fincher',
     'On his fifth wedding anniversary, a man becomes the prime suspect when his wife suddenly disappears.', None),
    ('Forrest Gump', 'Drama', 1994, 'Robert Zemeckis',
     'A kind-hearted man from Alabama drifts through several decades of American history, often by accident.', None),
    ('The Shawshank Redemption', 'Drama', 1994, 'Frank Darabont',
     'A banker convicted of murder forms an unlikely friendship in prison while quietly planning his future.', None),
    ('Toy Story', 'Family', 1995, 'John Lasseter',
     'A cowboy doll feels threatened when a flashy space ranger toy becomes the new favourite in the bedroom.', None),
    ('Superbad', 'Comedy', 2007, 'Greg Mottola',
     'Two high-school friends try to make the most of their last chance to party before graduation.', None),
    ('Free Solo', 'Documentary', 2018, 'Jimmy Chin and Elizabeth Chai Vasarhelyi',
     'Climber Alex Honnold prepares to scale the face of El Capitan without ropes or safety gear.', None),
    ('The Notebook', 'Romance', 2004, 'Nick Cassavetes',
     'A young couple from different backgrounds fall in love one summer, and years later their story is read aloud.', None),
]

# username, movie title, rating, comment, date, status, rejection message
REVIEWS = [
    ('sara_m', '10 Things I Hate About You', 4,
     'The dialogue is sharp and funny, and the two leads have great chemistry. The ending is a little rushed, '
     'but it is still one of my favourite teen romances.', date(2026, 10, 28), 'Pending', ''),
    ('omar_k', 'The Breakfast Club', 5,
     'A film about five people who finally stop performing for each other. The library scene is the heart of it, '
     'and it still feels real today.', date(2026, 10, 27), 'Pending', ''),
    ('user123', 'The Princess Diaries', 1, 'Boring. Nothing happens.', date(2026, 10, 26), 'Pending', ''),
    ('malak_a', 'Tune in for Love', 4,
     'A quiet, bittersweet love story. The small moments say more than the dialogue, and the 1990s setting '
     'is beautifully done.', date(2026, 10, 3), 'Approved', ''),
    ('malak_a', 'The Breakfast Club', 5,
     'Five teenagers who could not be more different end up sharing the most honest conversation of their year. '
     'I rewatch it whenever I need a reminder that labels never tell the whole story.', date(2026, 10, 12), 'Approved', ''),
    ('omar_k', '10 Things I Hate About You', 5,
     'The witty dialogue makes it fun, but the characters are what make it memorable.', date(2026, 10, 15), 'Approved', ''),
    ('malak_a', 'The Princess Diaries', 4,
     'A sweet coming-of-age story about learning to believe in yourself.', date(2026, 10, 18), 'Approved', ''),
    ('sara_m', 'The Princess Diaries', 2, 'Not for me.', date(2026, 10, 20), 'Rejected',
     'Your review is too short to publish. Please explain your rating in a few sentences and submit it again.'),
]


class Command(BaseCommand):
    help = 'Loads the demo accounts, movies and reviews.'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='Delete existing data first.')

    @transaction.atomic  # all or nothing: a failure leaves the database unchanged
    def handle(self, *args, **options):
        if options['reset']:
            posters = [movie.poster for movie in Movie.objects.exclude(poster='')]
            # Remove the old poster files too, but only once the new data is safely saved.
            transaction.on_commit(lambda: [p.storage.delete(p.name) for p in posters])
            Review.objects.all().delete()
            Movie.objects.all().delete()
            User.objects.all().delete()
        elif User.objects.exists() or Movie.objects.exists():
            raise CommandError('The database already has data. Use --reset to replace it.')

        users = {}
        for username, email, password, role, status in USERS:
            user = User(username=username, email=email, role=role, status=status)
            user.set_password(password)  # stored hashed, never as plain text
            user.full_clean()            # rejects a role or status the model doesn't allow
            user.save()
            users[username] = user

        movies = {}
        for title, genre, year, director, description, poster in MOVIES:
            movie = Movie(title=title, genre=genre, release_year=year, director=director,
                          description=description, created_by=users['admin'])
            if poster:
                with open(POSTERS / poster, 'rb') as image:
                    movie.poster.save(poster, File(image), save=False)  # copies it into media/posters/
            movie.full_clean()  # same validation the forms will use
            movie.save()
            movies[title] = movie

        for username, title, rating, comment, day, status, reason in REVIEWS:
            review = Review(user=users[username], movie=movies[title], rating=rating, comment=comment,
                            review_date=day, status=status, rejection_message=reason)
            review.full_clean()
            review.save()

        self.stdout.write(self.style.SUCCESS(
            f'Loaded {len(USERS)} accounts, {len(MOVIES)} movies and {len(REVIEWS)} reviews.'))
