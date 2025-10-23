import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from data_models import db, Author, Book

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


# Homepage

@app.route('/')
def home():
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
    if request.method == 'POST':
        name = request.form['name']
        birth_date_str = request.form['birth_date']
        date_of_death_str = request.form['date_of_death']

        # strings in echte Python-date-Objekte umwandeln
        birth_date = datetime.strptime(birth_date_str, "%Y-%m-%d").date() if birth_date_str else None
        date_of_death = datetime.strptime(date_of_death_str, "%Y-%m-%d").date() if date_of_death_str else None

        new_author = Author(name=name, birth_date=birth_date or None, date_of_death=date_of_death or None)
        db.session.add(new_author)
        db.session.commit()

        flash(f"Autor '{name}' wurde erfolgreich hinzugefügt!", "success")
        return redirect(url_for('add_author'))

    return render_template('add_author.html')


# add book

@app.route('/add_book', methods=['GET', 'POST'])
def add_book():
    authors = Author.query.order_by(Author.name).all()  # Für Dropdown

    if request.method == 'POST':
        isbn = request.form['isbn']
        title = request.form['title']
        publication_year = request.form['publication_year']
        author_id = request.form['author_id']

        new_book = Book(isbn=isbn, title=title, publication_year=publication_year, author_id=author_id)
        db.session.add(new_book)
        db.session.commit()

        flash(f"Buch '{title}' wurde erfolgreich hinzugefügt!", "success")
        return redirect(url_for('add_book'))

    return render_template('add_book.html', authors=authors)

@app.route('/book/<int:book_id>/delete', methods=['POST'])
def delete_book(book_id):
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
    # with app.app_context():
    #     db.create_all()
    app.run(host="0.0.0.0", debug=True,  port=5002, use_reloader=False)