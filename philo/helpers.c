/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   helpers.c                                          :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: zshkukan <zshkukan@student.42amman.com>    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/06/15 08:55:36 by zshkukan          #+#    #+#             */
/*   Updated: 2026/06/16 17:51:25 by zshkukan         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "header.h"

int	isdigit_p(char s)
{
	if (s >= '0' && s <= '9')
	{
		return (1);
	}
	return (0);
}

long	atol_p(char *num)
{
	int		index;
	long	lnum;

	lnum = 0;
	index = 0;
	while (num[index])
	{
		lnum = (lnum * 10) + (num[index] - '0');
		index++;
	}
	return (lnum);
}

int	check_overflow(char *num)
{
	int			len;
	long long	lnum;

	len = 0;
	lnum = 0;
	while (num[len])
		len++;
	if (len > 10)
		return (1);
	lnum = atol_p(num);
	if (lnum > 2147483647)
		return (1);
	return (0);
}

long	get_time_ms(void)
{
	struct timeval	v;

	gettimeofday(&v, NULL);
	return (v.tv_sec * 1000L + v.tv_usec / 1000L);
}
