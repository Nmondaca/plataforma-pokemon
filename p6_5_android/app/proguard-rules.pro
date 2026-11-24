# kotlinx.serialization: conservar los serializadores generados de los modelos.
-keepattributes *Annotation*, InnerClasses
-keepclassmembers @kotlinx.serialization.Serializable class cl.p6.pokedex.** {
    *** Companion;
    kotlinx.serialization.KSerializer serializer(...);
}
-keep,includedescriptorclasses class cl.p6.pokedex.**$$serializer { *; }
