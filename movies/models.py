from django.db import models
from django.contrib.auth.hashers import make_password, check_password as django_check_password

class UsersData(models.Model):
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)  # Store hashed password
    pfp = models.CharField(max_length=255, default='assets/pfp/default.jpeg')

    def __str__(self):
        return f"{self.id}: {self.username} ({self.email}) - {self.pfp}"

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        return django_check_password(raw_password, self.password)

# Create your models here.

class MovieList(models.Model):
    name = models.CharField(max_length=100)
    user = models.ForeignKey(UsersData, on_delete=models.CASCADE, related_name='lists')
    created_at = models.DateTimeField(auto_now_add=True)

class MovieListItem(models.Model):
    movie_list = models.ForeignKey(MovieList, on_delete=models.CASCADE, related_name='items')
    tmdb_id = models.IntegerField()
    added_at = models.DateTimeField(auto_now_add=True)

class Watchlist(models.Model):
    user = models.OneToOneField(UsersData, on_delete=models.CASCADE, related_name='watchlist')

class WatchlistItem(models.Model):
    watchlist = models.ForeignKey(Watchlist, on_delete=models.CASCADE, related_name='items')
    tmdb_id = models.IntegerField()
    added_at = models.DateTimeField(auto_now_add=True)

class MovieRating(models.Model):
    user = models.ForeignKey(UsersData, on_delete=models.CASCADE, related_name='ratings')
    tmdb_id = models.IntegerField()
    rating = models.PositiveSmallIntegerField()  # 1-10
    rated_at = models.DateTimeField(auto_now=True)
    class Meta:
        unique_together = ('user', 'tmdb_id')

class UserMdata(models.Model):
    user = models.ForeignKey(UsersData, on_delete=models.CASCADE, related_name='mdata')
    movie_id = models.IntegerField()  # TMDB movie id
    rating = models.PositiveSmallIntegerField()  # 1-10
    watched_at = models.DateTimeField(auto_now_add=True)  # Date watched
    
    # Removed unique_together constraint to allow multiple watches of the same movie
    class Meta:
        # Allow multiple entries for the same user and movie (re-watches)
        pass

class UserWdata(models.Model):
    user = models.ForeignKey(UsersData, on_delete=models.CASCADE, related_name='wdata')
    movie_id = models.IntegerField()  # TMDB movie id
    
    class Meta:
        unique_together = ('user', 'movie_id')
