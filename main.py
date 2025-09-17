import discord
from discord.ext import commands
import asyncio
import os
import subprocess

TOKEN = os.getenv("MTQxNzc4NzM4NTgwMjEzMzU4Ng.GQ48eR.rSA_uy524nf6RiEOyWDZ5224DKL4rUVfR1UnQw")

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

voice_clients = {}
user_settings = {}  # per guild voice settings


# --- Run Piper TTS and generate audio ---
def synthesize_tts(text, voice="en_US-amy", speed=1.0, filename="speech.wav"):
    cmd = [
        "./piper/piper",
        "--model", f"./piper/models/{voice}.onnx",
        "--output_file", filename,
        "--length_scale", str(1.0/speed)
    ]
    process = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    process.communicate(input=text.encode("utf-8"))
    return filename


@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")


@bot.command()
async def join(ctx):
    """Join voice channel and start reading messages"""
    if ctx.author.voice is None:
        await ctx.send("❌ You must be in a voice channel first.")
        return

    channel = ctx.author.voice.channel
    vc = await channel.connect()
    voice_clients[ctx.guild.id] = vc
    user_settings[ctx.guild.id] = {"voice": "en_US-amy", "speed": 1.0}
    await ctx.send("✅ Joined! Now I will read messages in this channel.")


@bot.command()
async def leave(ctx):
    """Leave the voice channel"""
    if ctx.guild.id in voice_clients:
        await voice_clients[ctx.guild.id].disconnect()
        del voice_clients[ctx.guild.id]
        await ctx.send("👋 Left the voice channel.")


@bot.command()
async def setvoice(ctx, voice: str):
    """Change accent/voice (must match installed Piper voice model name)"""
    if ctx.guild.id in user_settings:
        user_settings[ctx.guild.id]["voice"] = voice
        await ctx.send(f"🔊 Voice set to `{voice}`.")


@bot.command()
async def setspeed(ctx, speed: float):
    """Change speaking speed"""
    if ctx.guild.id in user_settings:
        user_settings[ctx.guild.id]["speed"] = speed
        await ctx.send(f"⚡ Speaking speed set to `{speed}`.")


@bot.event
async def on_message(message):
    if message.author.bot:
        return

    await bot.process_commands(message)

    if message.guild and message.guild.id in voice_clients:
        vc = voice_clients[message.guild.id]

        if vc.is_playing():
            return  # skip if already speaking

        settings = user_settings.get(message.guild.id, {"voice": "en_US-amy", "speed": 1.0})
        filename = synthesize_tts(
            text=message.content,
            voice=settings["voice"],
            speed=settings["speed"],
            filename="speech.wav"
        )

        vc.play(discord.FFmpegPCMAudio(filename))
