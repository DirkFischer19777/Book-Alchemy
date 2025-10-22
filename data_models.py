from flask_sqlalchemy import SQLAlchemy

""" 
This module defines SQLAlchemy database models for a simple library system.

It includes two models:
- Author: Represents a book author with personal data and a one-to-many relationship to books.
- Book: Represents a book with title, ISBN, publication year, and a reference to its author.
"""

# SQLAlchemy-Objekt, wird in app.py mit der Flask-App verbunden
db = SQLAlchemy()

# -----------------------------
# Modell: Author
# -----------------------------
class Author(db.Model):
    """
        Represents an author in the database.

        Attributes:
            id (int): Primary key, unique identifier for the author.
            name (str): Full name of the author, cannot be null.
            birth_date (date): Optional date of birth.
            date_of_death (date): Optional date of death.
            books (list[Book]): Relationship to the books written by the author.
        """

    __tablename__ = 'authors'  # Tabellenname

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    birth_date = db.Column(db.Date, nullable=True)
    date_of_death = db.Column(db.Date, nullable=True)

    # Beziehung zu Book
    books = db.relationship('Book', backref='author', lazy=True)

    def __repr__(self):
        return f"<Author {self.name}>"

    def __str__(self):
        return f"{self.name} ({self.birth_date} - {self.date_of_death})"

# -----------------------------
# Modell: Book
# -----------------------------
class Book(db.Model):
    """
        Represents a book in the database.

        Attributes:
            id (int): Primary key, unique identifier for the book.
            isbn (str): Unique ISBN number of the book, cannot be null.
            title (str): Title of the book, cannot be null.
            publication_year (int): Year the book was published.
            author_id (int): Foreign key linking the book to its author.
        """

    __tablename__ = 'books'  # Tabellenname

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    isbn = db.Column(db.String(20), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    publication_year = db.Column(db.Integer, nullable=True)

    # Foreign Key zu Author
    author_id = db.Column(db.Integer, db.ForeignKey('authors.id'), nullable=False)

    def __repr__(self):
        return f"<Book {self.title}>"

    def __str__(self):
        return f"{self.title} ({self.publication_year}) by {self.author.name if self.author else 'Unknown'}"
