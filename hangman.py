import os

from flask import Flask, request, render_template, jsonify
import json
import requests
from flask_sqlalchemy import SQLAlchemy
from wonderwords import RandomWord

r = RandomWord()
db = SQLAlchemy()


class GameVariables(db.Model):
	__tablename__ = 'game_variables'
	id = db.Column(db.Integer, primary_key=True)
	name = db.Column(db.String(100, collation='NOCASE'), nullable=False, unique=True)
	value = db.Column(db.String(100), nullable=False)


class Messages(db.Model):
	__tablename__ = "messages"
	id = db.Column(db.Integer, primary_key=True)
	game_round = db.Column(db.Integer, nullable=False)
	sender = db.Column(db.String(100))
	message = db.Column(db.String(500), nullable=False)
	timestamp = db.Column(db.Integer)


class Highscore(db.Model):
	__tablename__ = "highscore"
	id = db.Column(db.Integer, primary_key=True)
	game_round = db.Column(db.Integer, nullable=False)
	score = db.Column(db.Integer, nullable=False)


# Class-based application configuration
class ConfigClass(object):
	""" Flask application config """

	# Flask settings
	SECRET_KEY = os.urandom(32).hex()

	# Flask-SQLAlchemy settings
	SQLALCHEMY_DATABASE_URI = 'sqlite:///hangman_game.sqlite'  # File-based SQL database
	SQLALCHEMY_TRACK_MODIFICATIONS = False  # Avoids SQLAlchemy warning


# Create Flask app
app = Flask(__name__)
app.config.from_object(__name__ + '.ConfigClass')  # configuration
app.app_context().push()  # create an app context before initializing db
db.init_app(app)  # initialize database
db.create_all()  # create database if necessary

HUB_URL = 'https://temporary-server.de/'
# HUB_URL = 'http://localhost:5555'
HUB_AUTHKEY = 'Crr-K3d-2N'
CHANNEL_AUTHKEY = '22334455'
CHANNEL_NAME = "Hangman"
CHANNEL_ENDPOINT = "http://vm954.rz.uni-osnabrueck.de/user056/hangman.wsgi"
# CHANNEL_ENDPOINT = "http://localhost:5002"
CHANNEL_FILE = 'hangman_messages.json'
VARIABLE_FILE = 'hangman_variables.json'


@app.cli.command('register')
def register_command():
	global CHANNEL_AUTHKEY, CHANNEL_NAME, CHANNEL_ENDPOINT

	# send a POST request to server /channels
	response = requests.post(HUB_URL + '/channels', headers={'Authorization': 'authkey ' + HUB_AUTHKEY},
							 data=json.dumps({"name": CHANNEL_NAME,
	                                          "endpoint": CHANNEL_ENDPOINT,
	                                          "authkey": CHANNEL_AUTHKEY}))

	if response.status_code != 200:
		print("Error creating channel: " + str(response.status_code))
		return

	create_start_message()


def create_start_message():
	"""
	Creates the start message of the bot and initializes the variables.
	"""
	# add the start Game Variables to the database
	already_tried = GameVariables(name="already_tried", value="")
	db.session.add(already_tried)
	lives = GameVariables(name="lives", value="9")
	db.session.add(lives)
	# get the first random word
	word = r.word(word_max_length=12, regex="[a-zA-Z]+")
	word = word.upper()
	word = word.replace("", " ")[1:]
	word = GameVariables(name="word", value=word)
	db.session.add(word)
	db.session.commit()
	amount_of_letters = int(len(GameVariables.query.filter_by(name="word").first().value) / 2)
	underscored_word = GameVariables(name="underscored_word", value="_ " * amount_of_letters)
	db.session.add(underscored_word)
	round_finished = GameVariables(name="round_finished", value="False")
	db.session.add(round_finished)
	game_round = GameVariables(name="game_round", value="1")
	db.session.add(game_round)
	db.session.commit()

	word = GameVariables.query.filter_by(name="word").first().value
	lives = GameVariables.query.filter_by(name="lives").first().value
	underscored_word = GameVariables.query.filter_by(name="underscored_word").first().value

	first_word_message = ("Okay, let's start the first round! Try to guess this word: " + underscored_word +
	                      ". What is your first guess?")

	# add message and score to database
	db.session.add(Messages(game_round=1, sender="Bot", message=first_word_message))
	db.session.add(Highscore(game_round=1, score=150))
	db.session.commit()

	# update json files
	messages, variables = read_game_files()
	messages.append({'content': first_word_message, 'sender': "Bot", 'timestamp': ""})
	variables.append({'word': word, 'game_round': 1, 'underscored_word': underscored_word, 'lives': int(lives),
	                  'already_tried': "", 'round_finished': "False"})
	variables.append({"current_game_score": 150})
	save_variables(variables)
	save_messages(messages)

	return jsonify(read_game_files())


def check_authorization(request):
	global CHANNEL_AUTHKEY
	# check if Authorization header is present
	if 'Authorization' not in request.headers:
		return False
	# check if authorization header is valid
	if request.headers['Authorization'] != 'authkey ' + CHANNEL_AUTHKEY:
		return False
	return True


@app.route('/health', methods=['GET'])
def health_check():
	global CHANNEL_NAME
	if not check_authorization(request):
		return "Invalid authorization", 400
	return jsonify({'name': CHANNEL_NAME}), 200


# GET: Return list of messages and variables
@app.route('/', methods=['GET'])
def home_page():
	if not check_authorization(request):
		return "Invalid authorization", 400
	return jsonify(read_game_files())


# POST: Send a message
@app.route('/', methods=['POST'])
def send_message():
	# fetch channels from server
	# check authorization header
	if not check_authorization(request):
		return "Invalid authorization", 400
	# check if message is present
	message = request.json
	if not message:
		return "No message", 400
	if not 'content' in message:
		return "No content", 400
	if not 'sender' in message:
		return "No sender", 400
	if not 'timestamp' in message:
		return "No timestamp", 400

	# get current game round and messages from the user in this round
	current_game_round = int(GameVariables.query.filter_by(name="game_round").first().value)
	user_messages_in_current_round = Messages.query.filter_by(game_round=current_game_round).first()

	messages, _ = read_game_files()

	# if there are no user messages in the current round and the current round is not the first round, delete the
	# messages from the previous round from the messages list
	if not user_messages_in_current_round and current_game_round > 1:
		del messages[0:len(messages) - 1]

	# add user message to json file
	messages.append({'content': message['content'], 'sender': message['sender'], 'timestamp': message['timestamp']})

	# check user message and generate bot response
	response = check_message(message['content'])

	# add bot response to json file
	messages.append({'content': response, 'sender': "Bot", 'timestamp': message['timestamp']})

	save_messages(messages)

	# add messages to database
	db.session.add(Messages(game_round=current_game_round, sender=message['sender'], message=message['content'],
	                        timestamp=message['timestamp']))
	db.session.add(Messages(game_round=current_game_round, sender="Bot", message=response, timestamp=message[
		'timestamp']))
	db.session.commit()

	_, variables = read_game_files()

	# update variables in json file
	variables[0]['word'] = GameVariables.query.filter_by(name="word").first().value
	variables[0]['game_round'] = int(GameVariables.query.filter_by(name="game_round").first().value)
	variables[0]['underscored_word'] = GameVariables.query.filter_by(name="underscored_word").first().value
	variables[0]['lives'] = int(GameVariables.query.filter_by(name="lives").first().value)
	variables[0]['already_tried'] = GameVariables.query.filter_by(name="already_tried").first().value.replace(" ",
	                                                                                                          ", ")[1:]
	variables[0]['round_finished'] = GameVariables.query.filter_by(name="round_finished").first().value

	# update the current game score
	variables[1]['current_game_score'] = Highscore.query.filter_by(game_round=int(
		GameVariables.query.filter_by(name="game_round").first().value)).first().score

	save_variables(variables)

	return "OK", 200


def check_message(message):
	"""
	Checks the user message and generates a Bot response

	:param message: user message to be checked
	:return: response - Bot response
	"""

	# case 1: message is a single letter = a letter guess
	if len(message) == 1 and str.isalpha(message):
		response = process_letter_guess(message)
	# case 2: message contains a question mark and is thus a word guess
	elif "?" in message:
		# remove question mark
		word_guess = message.replace("?", "")
		# check if there is a word guess
		if len(word_guess) == 0:
			response = "To guess the word, please add your guess before or after the question mark."
		else:
			# capitalize the guess for comparison with the word
			word_guess = word_guess.upper()
			response = check_word_guess(word_guess)
	# case 3: message is "yes" or "no" -> check if the current word was guessed (only then the Bot asks if another
	# round should be started and a yes/no message is valid)
	elif message.upper() == "YES":
		round_finished = GameVariables.query.filter_by(name="round_finished").first()
		if round_finished.value == "True":
			response = start_new_game()
		else:
			response = ("Sorry, but I did not understand why you send '" + message + "'. If you want to start a new "
			                                                                         "round, please type 'new game' or '!'.")
	elif message.upper() == "NO":
		round_finished = GameVariables.query.filter_by(name="round_finished").first()
		if round_finished.value == "True":
			response = "Too bad. Let me know once you want to play again by typing 'new game' or '!'."
		else:
			response = ("Sorry, but I did not understand why you send '" + message + "'. If you do not want to play "
			                                                                         "anymore, you do not need to go on. If you want to start a new round, please type 'new game' "
			                                                                         "or '!'.")
	# case 4: message contains an exclamation mark or is "new game" and thus a new game should be started
	elif "!" in message or message == "new game":
		response = start_new_game()
	# case 5: invalid user message
	else:
		response = ("Sorry, but I did not understand your message. If you want to guess a letter, please only type "
		            "the letter. If you want to guess the word, please add a question mark (?) to your guess. "
		            "If you want to start a new game, please type 'new game' or '!'.")

	return response


def process_letter_guess(letter):
	"""
	Processes a letter guess.

	:param letter: letter the user guessed
	:return: response - Bot response
	"""

	# get game variables
	word = GameVariables.query.filter_by(name="word").first()
	already_tried = GameVariables.query.filter_by(name="already_tried").first()
	lives = GameVariables.query.filter_by(name="lives").first()
	underscored_word = GameVariables.query.filter_by(name="underscored_word").first()
	current_game_round = int(GameVariables.query.filter_by(name='game_round').first().value)
	current_score = Highscore.query.filter_by(game_round=current_game_round).first().score

	# capitalize letter
	letter = letter.upper()

	# check if letter was already used as a guess
	if letter in already_tried.value.split(" "):
		response = "You already tried this letter."
		return response
	else:
		# add letter to database
		response = "You chose the letter " + letter + "."
		new_already_tried = already_tried.value + " " + letter
		(db.session.query(GameVariables).filter(
			GameVariables.name == "already_tried").update({'value': new_already_tried}))
		db.session.commit()

	# check if the letter is in the word
	if letter in word.value:
		# if yes, replace the underscores with the letter
		hit_indices = []
		for i, char in enumerate(word.value):
			if char == letter:
				hit_indices.append(i)
		for index in hit_indices:
			new_underscored_word = underscored_word.value[:index] + letter + underscored_word.value[index + 1:]
			(db.session.query(GameVariables).filter(
				GameVariables.name == "underscored_word").update({'value': new_underscored_word}))
			db.session.commit()
		# if the underscored word is now the word (i.e. all letters are guessed), update the score and let the user know
		# ask if they want to play another round
		if underscored_word.value == word.value:
			# calculate the winning score
			# subtract 5 points as a penalty for each guess (which is the amount of guesses)
			# add 50 points for winning (necessary to prevent a negative score in case of a lot of guesses)
			new_score = current_score - (len(already_tried.value[1:].split(" ")) - 1) * 5 + 50
			(db.session.query(Highscore).filter(
				Highscore.game_round == current_game_round).update({'score': new_score}))
			db.session.commit()
			(db.session.query(GameVariables).filter(
				GameVariables.name == "round_finished").update({'value': "True"}))
			db.session.commit()
			response += ("\nThis is correct! Congratulations, you guessed the word! Do you want to start a new game?"
			             "(Yes/No)")
		else:
			response += "This is correct! What is your next guess?"
	# if the letter is not in the word, subtract a live and 10 from the current score
	else:
		new_score = current_score - 10
		(db.session.query(Highscore).filter(
			Highscore.game_round == current_game_round).update({'score': new_score}))
		new_lives_value = str(int(lives.value) - 1)
		(db.session.query(GameVariables).filter(
			GameVariables.name == "lives").update({'value': new_lives_value}))
		db.session.commit()
		# if there are no lives left, it's GAME OVER
		# ask the user if they want to start a new game
		if int(lives.value) == 0:
			# subtract 60 points as a penalty for Game Over (so that 0 is the min score for only false guesses)
			# add 5 points for each correctly guessed number until Game Over as a bonus for guessing part of the word
			tried_correct_letters = [letter for letter in already_tried.value[1:].split(" ") if len(letter) == 1 and
			                         letter in word.value]
			print(tried_correct_letters)
			new_score = current_score - 60 + len(tried_correct_letters) * 5
			(db.session.query(Highscore).filter(
				Highscore.game_round == current_game_round).update({'score': new_score}))
			db.session.commit()
			(db.session.query(GameVariables).filter(
				GameVariables.name == "round_finished").update({'value': "True"}))
			db.session.commit()
			response += ("\nThis is not correct, you lost your last life - GAME OVER! The correct "
			             "word would have been " + word.value + ". Do you want to start a new game? (Yes/No)")
		else:
			response += "\nThis is not correct. What is your next guess?"
	return response


def check_word_guess(word_guess):
	"""
	Checks a word guess.

	:param word_guess: word the user guessed
	:return: response - Bot response
	"""

	# get game variables
	word = GameVariables.query.filter_by(name="word").first()
	lives = GameVariables.query.filter_by(name="lives").first()
	already_tried = GameVariables.query.filter_by(name="already_tried").first()
	current_game_round = int(GameVariables.query.filter_by(name='game_round').first().value)
	current_score = Highscore.query.filter_by(game_round=current_game_round).first().score

	# remove blank spaces for comparison
	correct_word = word.value
	correct_word = correct_word.replace(" ", "")

	# check if the word was already used as a guess
	if word_guess in already_tried.value:
		response = "You already tried this word."
		return response

	# check if word guess length fits the word length
	if len(word_guess) < len(correct_word):
		response = "The word is too short."
	elif len(word_guess) > len(correct_word):
		response = "The word is too long."
	# check if word guess is correct
	elif correct_word == word_guess:
		# calculate the winning score
		# subtract 5 points as a penalty for each guess (which is the amount of guesses)
		# add 50 points for winning (necessary to prevent a negative score in case of a lot of guesses)
		new_score = current_score - (len(already_tried.value[1:].split(" ")) - 1) * 5 + 50
		(db.session.query(Highscore).filter(
			Highscore.game_round == current_game_round).update({'score': new_score}))
		db.session.commit()
		(db.session.query(GameVariables).filter(
			GameVariables.name == "underscored_word").update({'value': word.value}))
		(db.session.query(GameVariables).filter(
			GameVariables.name == "round_finished").update({'value': "True"}))
		db.session.commit()
		response = "That is correct! Congratulations, you guessed the word! Do you want to start a new game? (Yes/No)"
	# if the guess is incorrect, subtract a live and 10 from the current score
	else:
		new_score = current_score - 10
		(db.session.query(Highscore).filter(
			Highscore.game_round == current_game_round).update({'score': new_score}))
		new_already_tried = already_tried.value + " " + word_guess
		(db.session.query(GameVariables).filter(
			GameVariables.name == "already_tried").update({'value': new_already_tried}))
		db.session.commit()
		new_lives_value = str(int(lives.value) - 1)
		(db.session.query(GameVariables).filter(
			GameVariables.name == "lives").update({'value': new_lives_value}))
		db.session.commit()
		# check if there are lives left
		if int(lives.value) == 0:
			# subtract 60 points as a penalty for Game Over (so that 0 is the min score for only false guesses)
			# add 5 points for each correctly guessed number until Game Over as a bonus for guessing part of the word
			tried_correct_letters = [letter for letter in already_tried.value[1:].split(" ") if len(letter) == 1 and
			                         letter in word.value]
			new_score = current_score - 60 + len(tried_correct_letters) * 5
			(db.session.query(Highscore).filter(
				Highscore.game_round == current_game_round).update({'score': new_score}))
			db.session.commit()
			(db.session.query(GameVariables).filter(
				GameVariables.name == "round_finished").update({'value': "True"}))
			db.session.commit()
			response = ("\nThis is not correct, you lost your last life - GAME OVER! The correct "
			            "word would have been " + word.value + ". Do you want to start a new game? (Yes/No)")
		else:
			response = "\nThis is not correct. What is your next guess?"

	return response


def start_new_game():
	"""
	Starts a new round of Hangman.

	:return: response - Bot response
	"""

	round_finished = GameVariables.query.filter_by(name="round_finished").first()
	word = GameVariables.query.filter_by(name="word").first()
	current_game_round = GameVariables.query.filter_by(name="game_round").first().value

	# if the previous round was not finished, reveal the previous word first
	if round_finished.value == "False":
		response = "Alright! If you're curious, the word was " + word.value + "! "
		# set score of the current round to 0
		(db.session.query(Highscore).filter(
			Highscore.game_round == int(current_game_round)).update({'score': 0}))
		db.session.commit()
		_, variables = read_game_files()
		variables[1]['current_game_score'] = 0
		save_variables(variables)
	else:
		response = "Awesome, let's play another round! "

	# get a new word and update the game variables
	get_a_new_word_and_update_database()

	new_underscored_word = GameVariables.query.filter_by(name="underscored_word").first()
	response += ("The next word is this one: " + new_underscored_word.value + ". What is your first guess?")

	return response


def get_a_new_word_and_update_database():
	"""
	Generates a new random word and updates the game variables.
	"""

	# get a new random word
	new_word = r.word(word_max_length=12, regex="[a-zA-Z]+")
	# reformat it
	new_word = new_word.upper()
	new_word = new_word.replace("", " ")[1:]
	amount_of_letters = int(len(new_word) / 2)
	underscored_word = "_ " * amount_of_letters

	# reset game variables
	(db.session.query(GameVariables).filter(
		GameVariables.name == "already_tried").update({'value': ""}))
	(db.session.query(GameVariables).filter(
		GameVariables.name == "lives").update({'value': "9"}))
	(db.session.query(GameVariables).filter(
		GameVariables.name == "word").update({'value': new_word}))
	(db.session.query(GameVariables).filter(
		GameVariables.name == "underscored_word").update({'value': underscored_word}))
	(db.session.query(GameVariables).filter(
		GameVariables.name == "round_finished").update({'value': "False"}))
	game_round = GameVariables.query.filter_by(name="game_round").first()
	new_game_round_value = str(int(game_round.value) + 1)
	(db.session.query(GameVariables).filter(
		GameVariables.name == "game_round").update({'value': new_game_round_value}))
	db.session.commit()
	db.session.add(Highscore(game_round=int(GameVariables.query.filter_by(name='game_round').first().value),
	                         score=150))
	db.session.commit()

	# update current score
	_, variables = read_game_files()
	variables[1][str(int(GameVariables.query.filter_by(name='game_round').first().value) - 1)] = variables[1][
		'current_game_score']
	variables[1]['current_game_score'] = 150
	save_variables(variables)


def read_game_files():
	global CHANNEL_FILE, VARIABLE_FILE
	try:
		f = open(CHANNEL_FILE, 'r')
	except FileNotFoundError:
		return []
	try:
		messages = json.load(f)
	except json.decoder.JSONDecodeError:
		messages = []
	f.close()

	try:
		f = open(VARIABLE_FILE, 'r')
	except FileNotFoundError:
		return []
	try:
		variables = json.load(f)
	except json.decoder.JSONDecodeError:
		variables = []
	f.close()

	return messages, variables


def save_messages(messages):
	global CHANNEL_FILE
	with open(CHANNEL_FILE, 'w') as f:
		json.dump(messages, f)


def save_variables(variables):
	global VARIABLE_FILE
	with open(VARIABLE_FILE, 'w') as f:
		json.dump(variables, f)


# Start development web server
if __name__ == '__main__':
	app.run(port=5002, debug=True)
