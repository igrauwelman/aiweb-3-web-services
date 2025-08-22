# AIWeb Project 3 - Web Services

# Hangman - A Simple Game in the Form of a Simple Chatbot
The third project by Cosima Oprotkowitz and Isabel Grauwelman (Group 34) for the seminar "AI and the Web" taught by Dr. Tobias Thelen in WS2023/24 at the University of Osnabrück.


## Link
The _Hangman_ channel is accessible via a Osnabrück University server connection through the client at http://vm954.rz.uni-osnabrueck.de/user056/client.wsgi and then choosing the first channel named _Hangman_ (there are also other Hangman channels).


## Description
The _Hangman_ channel is part of a hub with different chat channels that include different chatbots. 
In this channel, the user can play a hangman game with the bot. Besides the chat, the user has an overview on their tried letters and 
words, the amount of lives left as well as an ASCII-art hangman that progresses in accordance to the user's mistakes.


It was built as a flask application (inside a provided environment) and deployed via a WSGI server.


## Files
**`static`** folder:
- `img/logo.png` - the logo image
- `style.css`, `home.css` - css files to style the html templates


**`templates`** folder:
- `home.html` - the overview of all channels
- `channel.html` - the template for the channel


**`hub.py`**: the hub for local development

**`channel.py`**: an example channel

**`client.py`**: the client file processing the messages and showing the channels

**`hangman.py`**: the Hangman channel processing user messages for the game of Hangman


**`hangman.wsgi`**: WSGI file of the app for the server application

**`client.wsgi`**: WSGI file of the app for the server application

**`requirements.txt`**: lists the required packages that need to be installed beforehand to make the application work

**`hangman_messages.json`**: contains the chat messages shown in the chat in the Hangman channel

**`hangman_variables.json`**: contains the game variables shown in the infoboxes in the Hangman channel 


## Installation
Do not forget to install the requirements beforehand via 'pip install -r requirements.txt'.

In case the html templates are given out with the wrong styles, hold down 'Strg/Ctrl'+'Shift'+'R' or 'Strg/Ctrl'+'F5' (in Windows/Linux) or 'Command'+'Alt'+'R' (in Apple) for a hard refresh of the page (and the cached files).


## How does it work?
It's very simple: A random word is generated with the use of the [Wonderwords Package](https://pypi.org/project/wonderwords) and the user can

(a) guess a letter by typing a single letter in the chat, which is then checked for if the word in question contains it

(b) guess a word by typing a word with a question mark before or after the word, which is then checked if it is correct

(c) start a new game by typing "new game" or an exclamation mark, which terminates the current round.

Each round starts with a score of 150. For each incorrect guess, 10 points will be deducted. The user can make 9 mistakes.

If they lose, 60 points will be deducted as a penalty (so that the minimum score is 60 in case no letter was guessed correctly until the game was 
over). However, for each letter they guessed correctly until then, 5 points will be added to the final score.

If they win by either guessing all letters or guessing the word, 50 points will be added for winning (to prevent negative scores), 
but for each guess they needed (the winning guess excluded), 5 points will be deducted as well.

Like that, the minimum score is 0 and the maximum score is 200.

**Example**: The word is C H A T.

The following score is the result of the user not guessing any letter correctly:

| Guess No.          | Correct?            | Lives Left         | Resulting Score                                      |
|--------------------|---------------------|--------------------|------------------------------------------------------|
| <center>1</center> | <center>no</center> | <center>8</center> | <center>140</center>                                 |
| <center>2</center> | <center>no</center> | <center>7</center> | <center>130</center>                                 |
| <center>3</center> | <center>no</center> | <center>6</center> | <center>120</center>                                 |
| <center>4</center> | <center>no</center> | <center>5</center> | <center>110</center>                                 |
| <center>5</center> | <center>no</center> | <center>4</center> | <center>100</center>                                 |
| <center>6</center> | <center>no</center> | <center>3</center> | <center>90</center>                                  |
| <center>7</center> | <center>no</center> | <center>2</center> | <center>80</center>                                  |
| <center>8</center> | <center>no</center> | <center>1</center> | <center>70</center>                                  |
| <center>9</center> | <center>no</center> | <center>0</center> | <center>60</center>                                  |
| <center>-</center> | <center>-</center>  | <center>-</center> | <center>60 - 60 (GAME OVER) + 0 * 5<br/>= 0</center> |


If the user guesses however 3 letters correctly, the following score is the result:

| Guess No.           | Correct?             | Lives Left         | Resulting Score                                       |
|---------------------|----------------------|--------------------|-------------------------------------------------------|
| <center>1</center>  | <center>no</center>  | <center>8</center> | <center>140</center>                                  |
| <center>2</center>  | <center>no</center>  | <center>7</center> | <center>130</center>                                  |
| <center>3</center>  | <center>yes</center> | <center>7</center> | <center>130</center>                                  |
| <center>4</center>  | <center>no</center>  | <center>6</center> | <center>120</center>                                  |
| <center>5</center>  | <center>yes</center> | <center>6</center> | <center>120</center>                                  |
| <center>6</center>  | <center>no</center>  | <center>5</center> | <center>110</center>                                  |
| <center>7</center>  | <center>no</center>  | <center>4</center> | <center>100</center>                                  |
| <center>8</center>  | <center>yes</center> | <center>4</center> | <center>100</center>                                  |
| <center>9</center>  |  <center>no</center> | <center>3</center> | <center>90</center>                                   |
| <center>10</center> | <center>no</center>  | <center>2</center> | <center>80</center>                                   |
| <center>11</center> | <center>no</center>  | <center>1</center> | <center>70</center>                                   |
| <center>12</center> | <center>no</center>  | <center>0</center> | <center>60</center>                                   |
| <center>-</center>  | <center>-</center>   | <center>-</center> | <center>60 - 60 (GAME OVER) + 3 * 5<br/>= 15</center> |


If the user guesses the word correctly, the score could be for example the following:

| Guess No.           | Correct?             | Lives Left         | Resulting Score                                        |
|---------------------|----------------------|--------------------|--------------------------------------------------------|
| <center>1</center>  | <center>no</center>  | <center>8</center> | <center>140</center>                                   |
| <center>2</center>  | <center>no</center>  | <center>7</center> | <center>130</center>                                   |
| <center>3</center>  | <center>yes</center> | <center>7</center> | <center>130</center>                                   |
| <center>4</center>  | <center>no</center>  | <center>6</center> | <center>120</center>                                   |
| <center>5</center>  | <center>yes</center> | <center>6</center> | <center>120</center>                                   |
| <center>6</center>  | <center>no</center>  | <center>5</center> | <center>110</center>                                   |
| <center>7</center>  | <center>no</center>  | <center>4</center> | <center>100</center>                                   |
| <center>8</center>  | <center>yes</center> | <center>4</center> | <center>100</center>                                   |
| <center>9</center>  | <center>yes</center> | <center>4</center> | <center>100</center>                                   |
| <center>-</center>  | <center>-</center>   | <center>-</center> | <center>100 + 50 (GAME WON) - 8 * 5<br/>= 110</center> |



## Suggestions for improvements
- a better user management, either by differentiating between different users (allow a channel per new "login") or by
differentiating between different users (allow for multiple players to play together which would require the channel to update
as soon as anyone in the channel has sent a message) 
- make the scoring more transparent
- make the score dependent on the word length
- allow for the user to think of a word that the bot should guess (but might not be fun)
- allow for different difficulty levels (e.g. vary length of the word to be guessed)
- add diversity to the Bot's responses (e.g. different formulations chosen at random)
- allow for other languages
- make the controls more user-friendly / intuitive or allow for more freedom in the user messages
- - make the end of a round more obvious (e.g. an animation)

