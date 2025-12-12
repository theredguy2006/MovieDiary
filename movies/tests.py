from django.test import TestCase, Client
from django.urls import reverse
from .models import UsersData, UserMdata, UserWdata

# Create your tests here.

class UserMovieEndpointsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = UsersData.objects.create(username='testuser', email='test@example.com', password='testpass')
        self.client.session['user_id'] = self.user.id
        self.client.session.save()
        self.tmdb_id = 12345

    def test_add_to_watchlist(self):
        response = self.client.post(reverse('api_add_to_watchlist'), data={"tmdb_id": self.tmdb_id}, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(UserWdata.objects.filter(user=self.user, movie_id=self.tmdb_id).exists())

    def test_add_duplicate_to_watchlist(self):
        UserWdata.objects.create(user=self.user, movie_id=self.tmdb_id)
        response = self.client.post(reverse('api_add_to_watchlist'), data={"tmdb_id": self.tmdb_id}, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('error', response.json())

    def test_remove_from_watchlist(self):
        UserWdata.objects.create(user=self.user, movie_id=self.tmdb_id)
        response = self.client.post(reverse('api_remove_from_watchlist'), data={"tmdb_id": self.tmdb_id}, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(UserWdata.objects.filter(user=self.user, movie_id=self.tmdb_id).exists())

    def test_remove_nonexistent_from_watchlist(self):
        response = self.client.post(reverse('api_remove_from_watchlist'), data={"tmdb_id": self.tmdb_id}, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('error', response.json())

    def test_rate_movie(self):
        response = self.client.post(reverse('api_add_watched_movie'), data={"tmdb_id": self.tmdb_id, "rating": 8}, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(UserMdata.objects.filter(user=self.user, movie_id=self.tmdb_id, rating=8).exists())

    def test_rate_movie_invalid_rating(self):
        response = self.client.post(reverse('api_add_watched_movie'), data={"tmdb_id": self.tmdb_id, "rating": 15}, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('error', response.json())

    def test_get_user_watched_movies(self):
        UserMdata.objects.create(user=self.user, movie_id=self.tmdb_id, rating=7)
        response = self.client.get(reverse('api_get_user_watched_movies'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('movies', response.json())
        self.assertEqual(response.json()['movies'][0]['movie_id'], self.tmdb_id)

    def test_get_recommendations_not_enough(self):
        response = self.client.get(reverse('api_recommendations'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('message', response.json())

    def test_get_recommendations_enough(self):
        # Add 10 watched movies
        for i in range(10):
            UserMdata.objects.create(user=self.user, movie_id=10000+i, rating=7)
        response = self.client.get(reverse('api_recommendations'))
        self.assertEqual(response.status_code, 200)
        # Success or handled by ML recommender
