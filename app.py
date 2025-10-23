import os
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, flash
from data_models import db, Author, Book
import re

"""
This Flask application manages a small library database with authors and books.

Features:
- View, search, and sort books and their authors.
- Add new authors and books through web forms.
- Delete books, automatically removing authors with no remaining books.
- Uses SQLite as the backend database with SQLAlchemy ORM.
"""

# Flask-App erstellen
app = Flask(__name__)
app.secret_key = 'super secret key'
# Basisverzeichnis
basedir = os.path.abspath(os.path.dirname(__file__))

# Database URI
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(basedir, 'data/library.sqlite')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# App mit SQLAlchemy verbinden
db.init_app(app)

#  Utility functions for validation
def validate_author_dates(birth_date, date_of_death):
    """Ensure that dates are valid and not in the future."""
    today = date.today()
    if birth_date and birth_date > today:
        return "Birth date cannot be in the future."
    if date_of_death and date_of_death > today:
        return "Date of death cannot be in the future."
    if birth_date and date_of_death and date_of_death < birth_date:
        return "Date of death cannot be before birth date."
    return None


def validate_isbn_format(isbn):
    """Check if the ISBN is valid (10 or 13 digits)."""
    if not re.match(r'^\d{10}(\d{3})?$', isbn):
        return "ISBN must be 10 or 13 digits."
    return None


# Homepage

@app.route('/')
def home():
    """
        Homepage displaying all books with search and sorting options.

        Query parameters:
            search (str): Optional search term for book titles or author names.
            sort_by (str): Sort order ('title' or 'author').

        Renders:
            home.html template with list of matching books.
        """

    search_query = request.args.get('search', '')  # angepasst
    sort_by = request.args.get('sort_by', 'title')

    query = Book.query.join(Author)

    # Suchfilter
    if search_query:
        query = query.filter(
            (Book.title.ilike(f"%{search_query}%")) | (Author.name.ilike(f"%{search_query}%"))
        )

    # Sortierung
    if sort_by == 'author':
        books = query.order_by(Author.name).all()
    else:
        books = query.order_by(Book.title).all()

    # Cover-URLs dynamisch hinzufügen
    for book in books:
        book.cover_url = f"https://covers.openlibrary.org/b/isbn/{book.isbn}-M.jpg"

    if search_query and not books:
        flash(f"Keine Bücher gefunden für '{search_query}'", "warning")

    return render_template('home.html', books=books, sort_by=sort_by)



# add author

@app.route('/add_author', methods=['GET', 'POST'])
def add_author():
    """
        Route for adding a new author.

        GET: Renders the author creation form.
        POST: Processes the submitted form data, converts date strings to date objects,
              and inserts a new Author record into the database.
        """

    if request.method == 'POST':
        name = request.form['name']
        birth_date_str = request.form['birth_date']
        date_of_death_str = request.form['date_of_death']

        # strings in echte Python-date-Objekte umwandeln
        birth_date = datetime.strptime(birth_date_str, "%Y-%m-%d").date() if birth_date_str else None
        date_of_death = datetime.strptime(date_of_death_str, "%Y-%m-%d").date() if date_of_death_str else None

        # Validate date consistency
        date_error = validate_author_dates(birth_date, date_of_death)
        if date_error:
            flash(date_error, "danger")
            return redirect(url_for('add_author'))

        # Check for duplicate author
        existing_author = Author.query.filter_by(name=name).first()
        if existing_author:
            flash(f"Author '{name}' already exists.", "warning")
            return redirect(url_for('add_author'))

        try:
            new_author = Author(name=name, birth_date=birth_date or None, date_of_death=date_of_death or None)
            db.session.add(new_author)
            db.session.commit()
            flash(f"Author '{name}' was successfully added!", "success")
        except Exception as e:  # Database error handling
            db.session.rollback()
            flash(f"Error while adding author: {e}", "danger")

        return redirect(url_for('add_author'))

    return render_template('add_author.html')


# add book

@app.route('/add_book', methods=['GET', 'POST'])
def add_book():
    """
        Route for adding a new book.

        GET: Displays the book form with an author dropdown list.
        POST: Creates and saves a new Book record linked to the selected author.
        """

    authors = Author.query.order_by(Author.name).all()  # Für Dropdown

    if request.method == 'POST':
        isbn = request.form['isbn']
        title = request.form['title']
        publication_year = request.form['publication_year']
        author_id = request.form['author_id']

        # Validate ISBN format
        isbn_error = validate_isbn_format(isbn)
        if isbn_error:
            flash(isbn_error, "danger")
            return redirect(url_for('add_book'))

        # Check for duplicate ISBN
        if Book.query.filter_by(isbn=isbn).first():
            flash(f"A book with ISBN '{isbn}' already exists.", "warning")
            return redirect(url_for('add_book'))

        # Check for duplicate title for the same author
        if Book.query.filter_by(title=title, author_id=author_id).first():
            flash(f"The book '{title}' already exists for this author.", "warning")
            return redirect(url_for('add_book'))

        try:
            new_book = Book(isbn=isbn, title=title, publication_year=publication_year, author_id=author_id)
            db.session.add(new_book)
            db.session.commit()
            flash(f"Book '{title}' was successfully added!", "success")
        except Exception as e:  # Error handling for DB issues
            db.session.rollback()
            flash(f"Error while adding book: {e}", "danger")

        return redirect(url_for('add_book'))

    return render_template('add_book.html', authors=authors)

@app.route('/book/<int:book_id>/delete', methods=['POST'])
def delete_book(book_id):
    """
        Route for deleting a book by its ID.

        If the associated author has no remaining books after deletion,
        the author record is also removed.

        Args:
            book_id (int): The ID of the book to delete.
        """

    book = Book.query.get_or_404(book_id)
    author = book.author

    try:
        db.session.delete(book)
        db.session.commit()  # Commit direkt nach Löschen

        # Prüfen, ob Autor noch Bücher hat
        if len(author.books) == 0:
            db.session.delete(author)
            db.session.commit()
            flash(f"Buch '{book.title}' und Autor '{author.name}' wurden gelöscht!", "success")
        else:
            flash(f"Buch '{book.title}' wurde gelöscht!", "success")

    except Exception as e:
        db.session.rollback()
        flash(f"Fehler beim Löschen: {e}", "danger")



    return redirect(url_for('home'))



if __name__ == '__main__':
    """
        Main entry point for running the Flask application.

        Runs in debug mode on port 5001 with automatic reloader disabled.
        """

  app.run(host="0.0.0.0", debug=True,  port=5002, use_reloader=False)  
