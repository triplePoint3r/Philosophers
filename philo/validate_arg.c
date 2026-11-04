/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   validate_arg.c                                     :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: zshkukan <zshkukan@student.42amman.com>    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/06/15 08:55:58 by zshkukan          #+#    #+#             */
/*   Updated: 2026/06/16 17:48:09 by zshkukan         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "header.h"

static int	check_input_content(char **argv)
{
	int	row;
	int	col;

	row = 1;
	while (argv[row])
	{
		col = 0;
		while (argv[row][col])
		{
			if (!isdigit_p(argv[row][col]))
			{
				return (1);
			}
			col++;
		}
		row++;
	}
	return (0);
}

static int	check_number(char **argv)
{
	int	row;

	row = 1;
	while (argv[row])
	{
		if (check_overflow(argv[row]))
			return (1);
		row++;
	}
	return (0);
}

int	validate_input(int argc, char **argv)
{
	if (5 != argc && 6 != argc)
	{
		printf("Usage: ./philo n_philo t_die t_eat t_sleep [must_eat]\n");
		return (1);
	}
	if (check_input_content(argv))
	{
		printf("Error: arguments must contain digits only\n");
		return (1);
	}
	if (check_number(argv))
	{
		return (1);
	}
	return (0);
}
