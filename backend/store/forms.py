from django import forms

class AddToCartForm(forms.Form):
    product_id = forms.IntegerField(widget=forms.HiddenInput)
    qty = forms.IntegerField(min_value=1, initial=1)
