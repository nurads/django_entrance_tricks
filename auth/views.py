from django.shortcuts import render
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Device
from .serializers import (
    DeviceSerializer,
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
)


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
        permission_classes=[IsAuthenticated],
        serializer_class=UserSerializer,  # Assuming you have a UserSerializer defined
    )
    def me(
        self,
        request,
    ):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["patch"],
        url_path="me/update",
        serializer_class=UserSerializer,
        permission_classes=[IsAuthenticated],
    )
    def update_profile(self, request, *args, **kwargs):
        serializer = self.get_serializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @action(
        detail=False,
        methods=["delete"],
        url_path="me/delete-account",
        permission_classes=[IsAuthenticated],
    )
    def delete_account(self, request, *args, **kwargs):
        request.user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class DeviceViewset(viewsets.mixins.CreateModelMixin, viewsets.GenericViewSet):
    serializer_class = DeviceSerializer
    queryset = Device.objects.all()
    permission_classes = [IsAuthenticated]
