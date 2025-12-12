# 🎬 Letterboxd Clone - Movie Tracking & Discovery Platform

A full-featured movie tracking and discovery web application built with Django, inspired by Letterboxd. Users can log movies they've watched, create custom lists, maintain watchlists, rate films, and get personalized recommendations.

![Django](https://img.shields.io/badge/Django-5.2.4-green.svg)
![Python](https://img.shields.io/badge/Python-3.13-blue.svg)
![SQLite](https://img.shields.io/badge/Database-SQLite-lightblue.svg)
![TMDB API](https://img.shields.io/badge/API-TMDB-orange.svg)

## ✨ Features

### 🔐 User Authentication & Management
- **Secure Registration & Login** - Custom user model with password hashing
- **Profile Management** - Update username, email, and profile pictures
- **Password Recovery** - OTP-based password reset system
- **Session Management** - Persistent login with "Keep me signed in" option

### 🎥 Movie Management
- **Movie Discovery** - Browse popular movies, search by title, filter by genre
- **Movie Logging** - Track movies you've watched with personal ratings (1-10 scale)
- **Re-watch Support** - Log the same movie multiple times for re-watches
- **Watchlist** - Save movies to watch later
- **Custom Lists** - Create and manage personal movie collections

### 📊 Data & Analytics
- **Personal Statistics** - View your movie watching history and patterns
- **Rating System** - Rate movies and see your rating history
- **Overall Ratings** - See community average ratings for movies
- **Watch Count Tracking** - Track how many times you've watched each movie

### 🤖 Smart Recommendations
- **AI-Powered Suggestions** - Get personalized movie recommendations based on your viewing history
- **Genre-Based Discovery** - Find movies in your preferred genres
- **Popular Movies** - Discover trending and highly-rated films
- **Minimum Data Requirement** - Requires 5+ watched movies for recommendations

### 🎨 User Interface
- **Responsive Design** - Works seamlessly on desktop and mobile devices
- **Modern UI/UX** - Clean, intuitive interface inspired by Letterboxd
- **Real-time Updates** - Dynamic content loading without page refreshes
- **Image Integration** - Movie posters and user profile pictures

## 🛠️ Technical Stack

### Backend
- **Django 5.2.4** - Web framework
- **Python 3.13** - Programming language
- **SQLite** - Database (easily configurable for PostgreSQL/MySQL)
- **Django ORM** - Database abstraction layer

### Frontend
- **HTML5/CSS3** - Structure and styling
- **JavaScript** - Interactive functionality
- **AJAX** - Asynchronous data loading
- **Responsive Design** - Mobile-first approach

### External APIs
- **The Movie Database (TMDB)** - Movie data, posters, and metadata
- **RESTful API Integration** - Real-time movie information

### Development Tools
- **Virtual Environment** - Isolated Python environment
- **Django Migrations** - Database schema management
- **Static File Serving** - Asset management for development

## 🚀 Quick Start

### Prerequisites
- Python 3.13+
- pip (Python package installer)
- **TMDB API Key** (free from The Movie Database)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/letterboxd-clone.git
   cd letterboxd-clone
   ```

2. **Get your free TMDB API key**
   - Go to [The Movie Database](https://www.themoviedb.org/settings/api)
   - Create a free account
   - Request an API key (it's free!)
   - Copy your API key

3. **Set up environment variables**
   
   **Option A: Using .env file (Recommended)**
   ```bash
   # Copy the example file
   cp env.example .env
   
   # Edit .env and add your API key
   # Replace 'your_tmdb_api_key_here' with your actual key
   TMDB_API_KEY=your_actual_api_key_here
   ```
   
   **Option B: Set environment variable directly**
   ```bash
   # Windows PowerShell
   $env:TMDB_API_KEY="your_actual_api_key_here"
   
   # Windows Command Prompt
   set TMDB_API_KEY=your_actual_api_key_here
   
   # macOS/Linux
   export TMDB_API_KEY="your_actual_api_key_here"
   ```

4. **Create and activate virtual environment**
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate
   
   # macOS/Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

5. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

6. **Set up the database**
   ```bash
   python manage.py migrate
   ```

7. **Create a superuser (optional)**
   ```bash
   python manage.py createsuperuser
   ```

8. **Run the development server**
   ```bash
   python manage.py runserver
   ```

9. **Access the application**
   - Open your browser and go to `http://127.0.0.1:8000`
   - Register a new account or use existing credentials

## 📁 Project Structure

```
letterboxd-clone/
├── manage.py                 # Django management script
├── requirements.txt          # Python dependencies
├── README.md                # Project documentation
├── db.sqlite3               # SQLite database
├── assets/                  # Static assets
│   ├── logo/               # Application logos
│   └── pfp/                # Profile pictures
├── letterboxd_clone/        # Django project settings
│   ├── __init__.py
│   ├── settings.py         # Project configuration
│   ├── urls.py             # Main URL routing
│   ├── wsgi.py             # WSGI configuration
│   └── asgi.py             # ASGI configuration
└── movies/                  # Main application
    ├── models.py           # Database models
    ├── views.py            # Business logic
    ├── urls.py             # App URL routing
    ├── admin.py            # Django admin configuration
    ├── apps.py             # App configuration
    ├── templates/          # HTML templates
    │   └── movies/
    │       ├── base.html
    │       ├── login.html
    │       ├── signup.html
    │       ├── homepage.html
    │       ├── your_movies.html
    │       ├── watchlist.html
    │       ├── recommendations.html
    │       └── ...
    └── migrations/         # Database migrations
```

## 🗄️ Database Schema

### Core Models
- **UsersData** - Custom user model with authentication
- **MovieList** - User-created movie collections
- **MovieListItem** - Movies within custom lists
- **Watchlist** - User's watchlist
- **WatchlistItem** - Movies in watchlist
- **MovieRating** - User ratings for movies
- **UserMdata** - Watched movies with ratings and timestamps
- **UserWdata** - Movies to watch later

### Key Features
- **One-to-Many Relationships** - Users can have multiple lists and ratings
- **Unique Constraints** - Prevent duplicate ratings and watchlist entries
- **Timestamp Tracking** - Track when movies were watched/rated
- **Re-watch Support** - Allow multiple entries for the same movie

## 🔧 Configuration

### Environment Variables
The app requires a TMDB API key to fetch movie data. You have two options:

**Option 1: Using .env file (Recommended)**
```bash
# Copy the example file
cp env.example .env

# Edit .env and add your API key
TMDB_API_KEY=your_actual_api_key_here
```

**Option 2: Set environment variable directly**
```bash
# Windows PowerShell
$env:TMDB_API_KEY="your_actual_api_key_here"

# Windows Command Prompt  
set TMDB_API_KEY=your_actual_api_key_here

# macOS/Linux
export TMDB_API_KEY="your_actual_api_key_here"
```

### TMDB API Setup
1. Visit [The Movie Database](https://www.themoviedb.org/settings/api)
2. Create a free account (no credit card required)
3. Request an API key (it's completely free!)
4. Copy your API key and add it to your environment variables

## 📱 Usage Guide

### Getting Started
1. **Register** - Create a new account with email and username
2. **Login** - Access your personalized dashboard
3. **Discover Movies** - Browse popular movies and search for specific titles
4. **Rate Movies** - Log movies you've watched with personal ratings
5. **Create Lists** - Organize movies into custom collections
6. **Build Watchlist** - Save movies you want to watch later
7. **Get Recommendations** - Receive personalized movie suggestions

### Key Features Walkthrough
- **Homepage** - Dashboard with recent activity and quick access
- **Your Movies** - Complete history of watched movies with ratings
- **Watchlist** - Movies saved for future viewing
- **Recommendations** - AI-powered movie suggestions
- **Account Settings** - Manage profile and preferences

## 🧪 Testing

### Run Tests
```bash
python manage.py test
```

### Test Coverage
- User authentication and registration
- Movie logging and rating functionality
- List creation and management
- Watchlist operations
- API endpoint responses

## 🚀 Deployment

### Production Setup
1. **Configure Settings** - Update `DEBUG=False` and add production database
2. **Static Files** - Run `python manage.py collectstatic`
3. **Database** - Set up PostgreSQL or MySQL for production
4. **Web Server** - Deploy with Gunicorn or similar WSGI server
5. **Reverse Proxy** - Use Nginx for static files and load balancing

### Environment Configuration
```python
# settings.py production overrides
DEBUG = False
ALLOWED_HOSTS = ['yourdomain.com']
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'your_db_name',
        'USER': 'your_db_user',
        'PASSWORD': 'your_db_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👨‍💻 Developer

**Your Name**
- GitHub: [@yourusername](https://github.com/yourusername)
- LinkedIn: [Your LinkedIn Profile](https://linkedin.com/in/yourprofile)
- Portfolio: [Your Portfolio Website](https://yourwebsite.com)

## 🙏 Acknowledgments

- [The Movie Database (TMDB)](https://www.themoviedb.org/) for movie data and images
- [Letterboxd](https://letterboxd.com/) for design inspiration
- Django community for excellent documentation and resources

## 📈 Future Enhancements

- [ ] Social features (follow users, see friends' activity)
- [ ] Advanced filtering and sorting options
- [ ] Movie review and comment system
- [ ] Export data functionality
- [ ] Mobile app development
- [ ] Advanced recommendation algorithms
- [ ] Movie trailer integration
- [ ] Calendar view for movie watching history

---

⭐ **Star this repository if you found it helpful!**

For questions or support, please open an issue or contact me directly.
