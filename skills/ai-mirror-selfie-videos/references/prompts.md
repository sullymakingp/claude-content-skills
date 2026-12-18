# Prompt templates

Fill in the `<...>` parts. Keep the face and hand lines word for word.

## 1. Model reference (one time)

Nano Banana 2, 9:16, 1k, 4 candidates. No reference images.

```
Mirror selfie of a woman, <age range e.g. mid-twenties>, <build e.g. slim with an athletic frame>,
<skin tone>, <hair colour, length and style>, <nail style e.g. short natural almond nails>.
She stands in front of a full-length bedroom mirror holding <phone e.g. a black smartphone in a
clear case> directly in front of her face, so her face is completely hidden behind the phone.
Only her right hand (holding the phone) is visible; her left hand rests in her pocket.
She wears a plain fitted white t-shirt and light blue straight-leg jeans.
Bedroom with a made bed, a plant in the lower left and soft daylight through sheer curtains.
Real phone-camera photo, natural skin texture, slight grain, not cinematic.
9:16 vertical, full body head to feet.
```

Save the chosen one as `_reusable/model/model_ref.png`. Copy the filled-in details into `model.md`.

## 2. Hook still (one time, clothing)

Nano Banana 2, 9:16, reference: `model_ref.png`.

```
The same woman as the reference image (same build, skin tone, hair, nails and phone), sitting on a
sofa in a cosy living room, looking down at her phone held in both hands at chest height. Her hair
falls forward and hides her face. Casual loungewear. Cushions, a throw, a lamp and a window behind
her give depth. Natural afternoon light, real phone-camera photo, slight grain. 9:16 vertical,
framed from the knees up with empty space on the left of the frame.
```

## 3. Hook motion (one time)

Kling 3.0, 5s, 9:16, sound off, start image = the hook still.

```
A grey plastic poly-mailer parcel is thrown in from the left edge of frame and hits the woman on
the shoulder; she flinches in surprise and the parcel drops into her lap. Her head stays down and
her hair keeps her face hidden throughout. Camera locked off, handheld phone feel, lighting
unchanged. No face reveal, no morphing, no extra fingers.
```

Cut the 1.0s around the impact. That is the hook.

## 4. Product still (every product, per shot)

Nano Banana 2, 9:16, references: product listing image(s) + `model_ref.png`.

```
Mirror selfie. The viewer sees the reflection; the phone held by the model is visible in the mirror.
Her face is hidden behind the phone held at face height.
The same woman as the model reference (<repeat details from model.md>).
Only the phone-holding hand is visible; her other hand is <in her pocket / behind her back / out of frame>.
She wears the exact <product name> from the product reference: <fabric>, <colour>, <cut>, <fit>, <length>,
<one or two signature details e.g. thigh-high slit, square neckline>.
Setting: <scene from the scene table>, <light e.g. soft afternoon light through sheer curtains>,
<2-3 real details e.g. plant lower left, framed print on the wall, unmade bed>.
Real phone-camera photo, natural skin texture, slight grain, not cinematic, not symmetrical.
9:16 vertical, <full body head to feet | close-up on the <detail>>.
```

For the close-up (shot B): "close-up on the <slit / neckline / strap / fabric texture>, mirror and phone edge still visible, face out of frame".

## 5. Product motion (every clip)

Kling 3.0, 5s, 9:16, sound off, start image = the approved still.

```
The woman stands in front of the mirror taking a phone selfie. Slight body sway, a small shift of
weight from one leg to the other. Phone held steady in front of her face. Her face stays hidden
the whole time. Subtle hair movement, fabric moves naturally with her. No head turn, no hand
near the face, no walking, no spinning. Camera and lighting unchanged. No morphing.
```

Variations for bigger differences between clips (still small and safe):
- "she shifts her hip and smooths the fabric at her waist with her free hand"
- "she turns her body a quarter to the side to show the silhouette, phone still covering her face"
- "she steps half a pace back from the mirror to show the full length"
