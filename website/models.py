from django.db import models


class Promise(models.Model):
    """A card in "What you can expect". Only switch on what is true for the business."""

    title = models.CharField(max_length=80)
    text = models.TextField(max_length=300)
    points = models.TextField(blank=True, help_text="Short points, one on each line.")
    active = models.BooleanField(
        default=False, help_text="Show it on the website. Only tick this when it is true and you can prove it."
    )
    order = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers come first.")

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "promise to customers"
        verbose_name_plural = "promises to customers"

    def __str__(self):
        return self.title
