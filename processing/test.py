import yt_dlp

def baixar_audio(url: str, pasta: str = './publico') -> str:
    opcoes = {
        'format': 'bestaudio/best',
        'outtmpl': f'{pasta}/%(title)s.%(ext)s',
        'noplaylist': True,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
    }

    with yt_dlp.YoutubeDL(opcoes) as ydl:
        info = ydl.extract_info(url, download=True)
        caminho = ydl.prepare_filename(info)

    # Depois da conversão, a extensão muda para .mp3
    return caminho.rsplit('.', 1)[0] + '.mp3'


arquivo = baixar_audio('https://www.youtube.com/watch?v=eNvUS-6PTbs&list=RDpWO718iy5mY&index=18')
print('Salvo em:', arquivo)