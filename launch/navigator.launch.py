# Copyright 2026 Universitat Jaume I - IRSLab / CIRTESU
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import LoadComposableNodes, Node
from launch_ros.descriptions import ComposableNode


def bool_launch_arg(context, name):
    value = LaunchConfiguration(name).perform(context).lower()
    if value in ("true", "1", "yes", "on"):
        return True
    if value in ("false", "0", "no", "off"):
        return False

    raise RuntimeError(
        f"Unsupported value '{value}' for launch argument '{name}'. Use true or false."
    )


def start_node(container, package, plugin, executable, name, parameters):
    """Load the node into a container that is already running, or give it its own process."""
    if container:
        return LoadComposableNodes(
            target_container=container,
            composable_node_descriptions=[
                ComposableNode(package=package, plugin=plugin, name=name, parameters=parameters)
            ],
        )
    return Node(
        package=package,
        executable=executable,
        name=name,
        output="screen",
        parameters=parameters,
    )


def launch_setup(context, *args, **kwargs):
    robot_namespace = LaunchConfiguration("robot_namespace").perform(context).strip("/")
    if not robot_namespace:
        raise RuntimeError("Launch argument 'robot_namespace' cannot be empty.")

    container = LaunchConfiguration("container").perform(context)
    environment = LaunchConfiguration("environment").perform(context)
    localization = LaunchConfiguration("localization").perform(context)
    publish_tf = bool_launch_arg(context, "publish_tf")

    if environment not in ("sim", "real"):
        raise RuntimeError(
            f"Unsupported environment '{environment}'. Use 'sim' or 'real'."
        )
    if localization not in ("sim", "real"):
        raise RuntimeError(
            f"Unsupported localization '{localization}'. Use 'sim' or 'real'."
        )

    odom_topic = (
        f"/{robot_namespace}/stonefish/odometry"
        if localization == "sim"
        else f"/{robot_namespace}/odometry/filtered"
    )

    parameters = {
        "odom_topic": odom_topic,
        "altitude_topic": f"/{robot_namespace}/sensors/altitude",
        "navigator_topic": f"/{robot_namespace}/navigator/navigation",
        "parent_frame": "world_ned",
        "child_frame": f"{robot_namespace}/base_link",
        "publish_tf": publish_tf,
    }

    nodes = [
        start_node(
            container,
            package="sura_navigator",
            plugin="sura_navigator::Navigator",
            executable="navigator",
            name="sura_navigator",
            parameters=[parameters],
        ),
    ]

    return [
        GroupAction(nodes),
    ]


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument("robot_namespace"),
            # Container that runs the navigator. Without one, it has its own process.
            DeclareLaunchArgument("container", default_value=""),
            DeclareLaunchArgument("environment", default_value="sim"),
            DeclareLaunchArgument("localization", default_value="real"),
            DeclareLaunchArgument("publish_tf", default_value="false"),
            OpaqueFunction(function=launch_setup),
        ]
    )
