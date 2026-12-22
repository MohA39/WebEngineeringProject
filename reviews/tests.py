"""Reviews: write, edit, resubmit, delete, My reviews, and the admin queue.  Run with:  python manage.py test reviews

The starter data gives sara_m a Pending review of "10 Things I Hate About You" and a Rejected
review of "The Princess Diaries"; omar_k and user123 also have Pending reviews.
"""
import io

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from movies.models import Movie

from .models import Review

PASSWORDS = {'admin': 'Admin1234', 'superadmin': 'Super1234'}
COMMENT = 'A lovely film with a great cast and a warm story.'


class ReviewTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', stdout=io.StringIO())

    def login(self, username):
        self.assertTrue(self.client.login(username=username, password=PASSWORDS.get(username, 'User1234')))

    def movie(self, title):
        return Movie.objects.get(title=title)

    def review(self, username, title):
        return Review.objects.get(user__username=username, movie__title=title)


class AccessTests(ReviewTestCase):
    def test_who_opens_what(self):
        pages = ['review_submit', 'my_reviews', 'review_queue']
        self.login('sara_m')
        self.assertEqual([self.client.get(reverse(p)).status_code for p in pages], [200, 200, 403])
        for admin in ['admin', 'superadmin']:
            self.login(admin)
            self.assertEqual([self.client.get(reverse(p)).status_code for p in pages], [403, 403, 200])

    def test_cannot_touch_someone_elses_review(self):
        omar = self.review('omar_k', 'The Breakfast Club')
        self.login('sara_m')
        self.assertEqual(self.client.get(reverse('review_edit', args=[omar.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse('review_delete', args=[omar.pk])).status_code, 403)
        self.assertTrue(Review.objects.filter(pk=omar.pk).exists())

    def test_missing_review(self):
        self.login('sara_m')
        self.assertContains(self.client.get(reverse('review_edit', args=[999])), 'Review not found', status_code=404)


class WriteReviewTests(ReviewTestCase):
    def post(self, **data):
        self.login('sara_m')
        return self.client.post(reverse('review_submit'), data)

    def test_new_review_is_pending(self):
        movie = self.movie('The Breakfast Club')  # sara_m hasn't reviewed it yet
        response = self.post(movie=movie.pk, rating=5, comment=f'  {COMMENT}  ')
        self.assertRedirects(response, reverse('my_reviews'))
        review = self.review('sara_m', movie.title)
        self.assertEqual((review.status, review.rating, review.comment), ('Pending', 5, COMMENT))
        self.assertEqual(review.review_date, timezone.localdate())

    def test_required_and_rules(self):
        errors = self.post().context['form'].errors
        self.assertEqual(set(errors), {'movie', 'rating', 'comment'})
        movie = self.movie('The Breakfast Club').pk
        errors = self.post(movie=movie, rating=6, comment='too short').context['form'].errors
        self.assertEqual(set(errors), {'rating', 'comment'})
        self.assertIn('comment', self.post(movie=movie, rating=3, comment='x' * 501).context['form'].errors)
        self.assertIn('comment', self.post(movie=movie, rating=3, comment='          ').context['form'].errors)

    def test_one_review_per_movie(self):
        response = self.post(movie=self.movie('10 Things I Hate About You').pk, rating=3, comment=COMMENT)
        self.assertIn('You already have a Pending review for this movie.', response.context['form'].errors['movie'][0])
        self.assertEqual(Review.objects.filter(user__username='sara_m').count(), 2)

    def test_writing_again_after_rejection_resubmits(self):
        rejected = self.review('sara_m', 'The Princess Diaries')
        response = self.post(movie=rejected.movie_id, rating=3, comment=COMMENT)
        self.assertRedirects(response, reverse('my_reviews'))
        rejected.refresh_from_db()
        self.assertEqual((rejected.status, rejected.rejection_message, rejected.comment), ('Pending', '', COMMENT))
        self.assertEqual(Review.objects.filter(user__username='sara_m').count(), 2)  # same review, not a new one

    def test_form_on_details_page(self):
        self.login('sara_m')
        movie = self.movie('The Breakfast Club')
        page = self.client.get(reverse('movie_detail', args=[movie.pk]))
        self.assertContains(page, 'name="fixed_movie"')
        bad = self.client.post(reverse('review_submit'), {'fixed_movie': movie.pk, 'rating': 4, 'comment': 'short'})
        self.assertEqual(bad.status_code, 400)
        self.assertContains(bad, 'The Breakfast Club', status_code=400)  # errors shown on the details page
        self.assertIn('comment', bad.context['review_form'].errors)
        good = self.client.post(reverse('review_submit'), {'fixed_movie': movie.pk, 'rating': 4, 'comment': COMMENT})
        self.assertRedirects(good, reverse('my_reviews'))
        page = self.client.get(reverse('movie_detail', args=[movie.pk]))
        self.assertNotIn('review_form', page.context)
        self.assertContains(page, 'You already have a')

    def test_admins_get_no_review_form(self):
        self.login('admin')
        page = self.client.get(reverse('movie_detail', args=[self.movie('The Breakfast Club').pk]))
        self.assertNotContains(page, 'Your review')


class EditDeleteTests(ReviewTestCase):
    def test_editing_an_approved_review_sends_it_back_to_pending(self):
        review = self.review('malak_a', 'Tune in for Love')
        self.login('malak_a')
        other = self.movie('The Breakfast Club').pk  # a sneaky attempt to move the review to another movie
        self.client.post(reverse('review_edit', args=[review.pk]), {'rating': 2, 'comment': COMMENT, 'movie': other})
        review.refresh_from_db()
        self.assertEqual((review.status, review.rating, review.movie.title), ('Pending', 2, 'Tune in for Love'))

    def test_delete_asks_first(self):
        review = self.review('sara_m', '10 Things I Hate About You')
        self.login('sara_m')
        self.assertContains(self.client.get(reverse('review_delete', args=[review.pk])), 'Delete review?')
        self.assertTrue(Review.objects.filter(pk=review.pk).exists())
        self.assertRedirects(self.client.post(reverse('review_delete', args=[review.pk])), reverse('my_reviews'))
        self.assertFalse(Review.objects.filter(pk=review.pk).exists())

    def test_my_reviews_shows_only_mine_with_rejection_reason(self):
        self.login('sara_m')
        response = self.client.get(reverse('my_reviews'))
        self.assertEqual({r.user.username for r in response.context['reviews']}, {'sara_m'})
        self.assertContains(response, 'Your review is too short to publish.')
        self.assertContains(response, 'Edit and resubmit')


class QueueTests(ReviewTestCase):
    def setUp(self):
        self.login('admin')
        self.pending = self.review('user123', 'The Princess Diaries')

    def test_pending_first_five_per_page(self):
        response = self.client.get(reverse('review_queue'))
        statuses = [r.status for r in response.context['page']]
        self.assertEqual(statuses[:3], ['Pending'] * 3)
        self.assertEqual((len(statuses), response.context['pending'], response.context['total']), (5, 3, 8))

    def test_approve(self):
        response = self.client.post(reverse('review_approve', args=[self.pending.pk]), {'next': '/reviews/queue/?page=2'})
        self.assertRedirects(response, '/reviews/queue/?page=2')
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.status, 'Approved')

    def test_approve_needs_post_and_a_pending_review(self):
        self.assertEqual(self.client.get(reverse('review_approve', args=[self.pending.pk])).status_code, 405)
        approved = self.review('malak_a', 'Tune in for Love')
        self.client.post(reverse('review_approve', args=[approved.pk]))
        rejected = self.review('sara_m', 'The Princess Diaries')
        self.client.post(reverse('review_approve', args=[rejected.pk]))
        rejected.refresh_from_db()
        self.assertEqual(rejected.status, 'Rejected')  # unchanged

    def test_unsafe_next_is_ignored(self):
        response = self.client.post(reverse('review_approve', args=[self.pending.pk]), {'next': 'https://evil.example/'})
        self.assertRedirects(response, reverse('review_queue'))

    def test_reject_needs_a_reason(self):
        url = reverse('review_reject', args=[self.pending.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(url, {'message': '   '})
        self.assertIn('A rejection message is required.', response.context['form'].errors['message'])
        self.assertIn('message', self.client.post(url, {'message': 'x' * 301}).context['form'].errors)
        self.client.post(url, {'message': 'Please explain your rating.'})
        self.pending.refresh_from_db()
        self.assertEqual((self.pending.status, self.pending.rejection_message), ('Rejected', 'Please explain your rating.'))

    def test_users_cannot_moderate(self):
        self.login('sara_m')
        self.assertEqual(self.client.post(reverse('review_approve', args=[self.pending.pk])).status_code, 403)
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.status, 'Pending')
