from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.response import Response
from .serializers import (
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
    DeviceSerializer,
)
from .models import Device

from rest_framework.decorators import action


# Create your views here.
class AuthViewset(viewsets.GenericViewSet):

    @action(
        detail=False,
        methods=["post"],
        url_path="login",
        serializer_class=LoginSerializer,
    )
    def login(
        self,
        request,
    ):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["post"],
        url_path="register",
        serializer_class=RegisterSerializer,
    )
    def register(
        self,
        request,
    ):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(
        detail=False,
        methods=["get"],
        url_path="me",
        serializer_class=UserSerializer,  # Assuming you have a UserSerializer defined
    )
    def me(
        self,
        request,
    ):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)


class DeviceViewset(viewsets.mixins.CreateModelMixin, viewsets.GenericViewSet):
    serializer_class = DeviceSerializer
    queryset = Device.objects.all()
