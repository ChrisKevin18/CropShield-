from config.config import IMAGE_SIZE

BACKBONES = ("MobileNetV2", "EfficientNetB0", "ResNet50")


def build_model(tf, backbone, classes, weights="imagenet"):
    keras = tf.keras
    architectures = {
        "MobileNetV2": keras.applications.MobileNetV2,
        "EfficientNetB0": keras.applications.EfficientNetB0,
        "ResNet50": keras.applications.ResNet50,
    }
    layers = keras.layers
    inputs = keras.Input((*IMAGE_SIZE, 3), name="rgb")
    augmentation = keras.Sequential([
        layers.RandomFlip("horizontal"),
        layers.RandomRotation(0.035, fill_mode="reflect"),
        layers.RandomTranslation(.025,.025,fill_mode="reflect"),
        layers.RandomBrightness(.035,value_range=(0,255)),
        layers.RandomZoom(0.08, fill_mode="reflect"),
        layers.RandomContrast(0.12),
    ], name="augmentation")
    values = augmentation(inputs)
    if backbone == "MobileNetV2":
        values = layers.Rescaling(1 / 127.5, offset=-1)(values)
    elif backbone == "ResNet50":
        red, green, blue = values[..., :1], values[..., 1:2], values[..., 2:3]
        values = layers.Concatenate()([layers.Rescaling(1, offset=-103.939)(blue),
                                      layers.Rescaling(1, offset=-116.779)(green),
                                      layers.Rescaling(1, offset=-123.68)(red)])
    base = architectures[backbone](include_top=False, weights=weights, input_shape=(*IMAGE_SIZE, 3))
    base.trainable = False
    values = base(values, training=False)
    embedding = layers.GlobalAveragePooling2D(name="embedding")(values)
    logits = layers.Dense(classes, name="logits")(layers.Dropout(0.25)(embedding))
    return keras.Model(inputs, logits, name=f"cropshield_{backbone.lower()}")


def compile_model(tf, model, learning_rate):
    model.compile(optimizer=tf.keras.optimizers.Adam(learning_rate),
                  loss=tf.keras.losses.SparseCategoricalCrossentropy(from_logits=True),
                  metrics=[tf.keras.metrics.SparseCategoricalAccuracy(name="accuracy")])


def unfreeze(tf, model, layer_count=30):
    base = next(layer for layer in model.layers if isinstance(layer, tf.keras.Model) and layer.name != "augmentation")
    base.trainable = True
    for layer in base.layers:
        layer.trainable = False
    for layer in base.layers[-layer_count:]:
        layer.trainable = not isinstance(layer, tf.keras.layers.BatchNormalization)
    return model


def inference_model(tf, model):
    return tf.keras.Model(model.input, [model.output, model.get_layer("embedding").output])
