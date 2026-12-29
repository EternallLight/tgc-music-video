# Write the shot list

Write it after the line times are known and the characters are approved.

1. Read `lyrics.json`, and the beats and sections if you have them. Cut on a beat or between lines, not in the middle of a word.
2. Write the story in five to ten sentences first. Let the user agree to it.
3. Give each sung line, or two short ones, a shot with the singer. Put the story into shots without singing.
4. Keep shots between 2 and 8 seconds. The video service makes 4 to 15 seconds, and a longer video costs more. A cut under 4 seconds is fine, the rest is thrown away.
5. Save money: use one video twice with `from` and `at`, for example for a wide view that comes back.
6. Run `RUN mv check`, then make the plain-colour draft and watch it with the music.

## What makes a shot work

- One clear action per shot. The end can stay open, so the next shot continues it.
- Name the camera: distance, side, movement. A side view shows the direction of a movement better than a front view.
- Check the logic. What is behind the character? Where does the thing in their hand come from? Which way does the door open? Does the light come from the same side as in the shot before?
- If a movement must end in one exact way, use an `end_frame`. It works only for silent shots.
- Change the distance between neighbouring shots. Two similar close-ups in a row look like a mistake.
- Repeat the important words of a place in every shot of that place. The image model does not remember the other pictures.
- For a long held note, write it into `motion`: "one uninterrupted open vowel, the mouth never closes".
