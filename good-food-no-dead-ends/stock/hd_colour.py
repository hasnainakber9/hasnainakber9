"""ffmpeg arguments that turn RGB frames into properly labelled HD video colour (BT.709).

Without them ffmpeg converts PNG frames with the old SD matrix (BT.601) and leaves the file unlabelled, so players
assume HD colour and show reds too orange and greens off. Use in place of "-pix_fmt yuv420p".
"""
BT709 = ["-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p,"
                "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709",
         "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
