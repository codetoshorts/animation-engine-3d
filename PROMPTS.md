# All the prompts, in order

With these prompts you make an animation like the one in the video: a human cannonball in a circus.

**How:** copy a box, paste it into Claude Code, press Enter. When it finishes, copy the next one. That's all.

Every prompt you see on screen in the video is here, word for word.

## 0 · Install (once)

Open [Claude Code](https://claude.com/claude-code) in an empty folder and paste this. It installs everything, Blender too:

```text
Install the free animation engine from github.com/codetoshorts/animation-engine-3d: clone it into ./animation-engine-3d, run ./animation-engine-3d/install.sh, run python3 animation-engine-3d/doctor.py, fix what you can, then tell me when /animation-engine-3d is ready.
```

The video says you install Blender and ffmpeg yourself: not any more, this box does it. The download can take a few minutes. All of it is free, except Claude Code: it needs a paid Claude plan or API credits.

Works on Mac (Apple chip) and Windows. If `/animation-engine-3d` doesn't appear, close Claude Code and open it again in the same folder.

## 1 · Story

Claude writes the story of the human cannonball from the video. Want your own? Change the three lines in the middle.

```text
/animation-engine-3d Write a short 3D animation, vertical, about 10 seconds.

Hero: a very proud human cannonball.
What happens: he shoots out of a cannon, does a somersault and flies past the lens.
Fact: the bang and the smoke are a separate effect, for the show.

Hook in the first second.
A joke every 4-5 seconds.
The end links to the start.
Only claim what's a fact.
Nobody talks. The pictures have to carry it.

Before writing, check the fact and tell me where you read it. If you can't check it, say so and stop.
Then show me a table with one row per moment: the second, what we see him do, his face, where the camera is, the joke, and what we hear.
Stop there and wait for my yes.
```

<details>
<summary>Do you want him to talk? Use this one instead</summary>

```text
/animation-engine-3d Write a short 3D animation, vertical, about 10 seconds.

Hero: a very proud human cannonball.
What happens: he shoots out of a cannon, does a somersault and flies past the lens.
Fact: the bang and the smoke are a separate effect, for the show.

Hook in the first second.
A joke every 4-5 seconds.
The end links to the start.
Only claim what's a fact.
He tells it himself while it happens to him, in lines of under eight words. The joke: what he says is not what we see.

Before writing, check the fact and tell me where you read it. If you can't check it, say so and stop.
Then show me a table with one row per moment: the second, what we see him do, his face, where the camera is, the joke, and the line he says.
Stop there and wait for my yes.
```

</details>

You get: a table with the story. Want a change? Just say it. Happy with it? Paste step 2.

## 2 · Character

Claude builds your character in 3D and shows him from every side.

```text
Design the hero of my story as an original toy character. First tell me in five lines: his silhouette (what makes him recognisable as a black shape), two or three colors and why they stand out from the set, his face, his hands, and what swings when he moves.
Then build him and show me one sheet with every side and every face. Tell me what is wrong before you tell me what is right: eyes too small? hands lost against the body? face unreadable from the side?
Fix it, make the sheet again and stop.
```

You get: a picture of your character from every side. Stay here until you like him.

## 3 · Movement

The character moves, with simple shapes. It is fast, so change here what you don't like.

```text
Plain shapes first, just to test the movement and the camera. Default light, no detail.
First give me the list of big moments with their second. Then animate them.
Rules: he crouches before he jumps. He stretches when he leaves and squashes when he lands. Eyes move before the head, the head before the hands. No pose shorter than 8 frames. No two faces in a row alike.
Run the check until it passes, make a still of each big moment, look at them, and correct what you see.
```

You get: stills of each big moment.

## 4 · Hardest shot and camera

The camera follows him like a drone, and you get the first test video.

```text
Pick the hardest shot of the story. Write its camera brief before the code: START, FOLLOW, ON EACH BEAT.
START is where we start. FOLLOW is what we're following. ON EACH BEAT is where we need to be at each big moment.
Fly the camera like a drone, in one take: it arrives a little late, leans into the curves, shakes on the hit, and never goes through anything.
Then make one test shot, fast and cheap. Look at it and tell me the seconds where the picture stops moving, or where I can't see his face.
```

You get: a quick test video. Everything after this step is slower, so get the camera right here. Something wrong? Say: `Fix those seconds and make the test video again.`

## 5 · Voice (skip it if nobody talks)

<details>
<summary>He talks: open this</summary>

**Free, with your own voice. First read your lines aloud into Voice Memos, drag the recording into your folder, and call it my_voice.m4a**

```text
I recorded the lines of my story. The file is my_voice.m4a, in this folder.
If the free word timing (faster-whisper) is missing, install it. Get the time of every word, put each line where the action needs it, run the check and tell me what moved.
```

**With ElevenLabs (uses the credits of your ElevenLabs plan)**

```text
I want to use ElevenLabs. Help me set it up step by step: create the .env file where my API key goes and tell me how to paste the key there myself, never in this chat. Then ask me for the ID of the voice I want.
Show me how many credits my lines cost and how many I have left. Don't generate anything until I say yes. Then put each line where the action needs it.
```

</details>

## 6 · Sound (and mouth, if he talks)

Two boxes: first Claude tells you which sounds to look for, then it puts each one on its exact moment.

**Which sounds you need**

```text
Which sounds does my story need? Give me a short list with what to search for, create the audio folder, and open it for me.
```

**Download them, for example from [freesound.org](https://freesound.org) (check the licence of each one), put them in that folder, and paste this**

```text
The movement is locked: don't touch it.
Read each hit straight out of the animation code. List every sound with its frame, its second and what we see on that frame. If we don't see it, we don't hear it.
Use the files in the audio folder, put each one on its exact frame. If there is music, slide it until its accent lands on a hit.
If he talks, check that his lips close on M, B and P, and keep the voice clear above everything.
Mix it, then measure the loudest peak of the finished video: it must stay below -1 dB.
```

You get: the test video with sound.

## 7 · Place and light

The circus. Change the first line if you want another place: a beach, a city, outer space, or your messy bedroom.

```text
The place is a circus. Build it in code.
Swap each plain piece for a finished one, in the same spot. Don't touch the movement.
Three depths: something near the lens, his place, and the far background. Nothing of his color behind his head.
Light: a sun with soft shadows, a sky that fills them, and an edge light behind him that draws his outline.
Make one picture in final quality at the hardest moment and show it to me. Then tell me how long the whole video will take on this computer.
```

You get: one finished picture. The first one takes a few minutes while Blender prepares the graphics card.

## 8 · Review, fix and final video

Three boxes: Claude looks for mistakes, fixes them, and makes the final video.

**Review**

```text
One frame every half second, in one sheet.
Where does the picture stop moving on?
Give me each second where that happens and the smallest change that fixes it: faster action, another pose, or a camera move.
Then list the faults you see, with their second: hands through the body, his face hidden, a cut head, a sound without its picture.
If a fault comes back, measure it: give me the number now and the number you want.
```

**Fix**

```text
Fix everything on that list in the cheap test video, then show me the sheet again. Don't start the final video yet.
```

**Final video**

```text
Render the whole video in final quality, with the sound. If it stops, continue where it was. When it's done, open the video, check it, and tell me where the MP4 is.
```

You get: your video, in the `out` folder of your shot. It won't be identical to mine: Claude builds a new one every time.

Coming back later in a new chat? Open the same folder and type `/animation-engine-3d Continue my last video.`

Want to know why each step is there, and the seven-part story from the video? Read the [guide](GUIDE.md). You don't need it to make your video.

Something went wrong? Copy the message into Claude Code and ask it to fix it. Common ones: [If something fails](GUIDE.md#if-something-fails).
