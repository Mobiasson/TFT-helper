from PIL import ImageDraw
def mark(im,y=None):
    """Draw the home button and, at height y, the arrow in the player list."""
    d=ImageDraw.Draw(im);w,h=im.size
    d.rectangle((w/2-.119*h,.872*h,w/2+.119*h,.943*h),fill=(36,65,92))
    if y is not None:d.polygon([(w-1,(y-.025)*h),(w-1,(y+.025)*h),(w-.02*h,y*h)],fill=(190,160,95))
    return im
